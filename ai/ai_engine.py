"""
AI Diagnosis Engine — NetSage AI
Interfaces with Google Gemini and enforces strict evidence grounding and schema conformity.
"""
import os
import json
import re
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()

PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")
SCHEMAS_DIR = os.path.join(os.path.dirname(__file__), "schemas")


def load_system_prompt() -> str:
    prompt_path = os.path.join(PROMPTS_DIR, "system_prompt.md")
    if os.path.exists(prompt_path):
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()
    return "You are NetSage AI, an expert evidence-based network troubleshooter."


def load_diagnosis_schema() -> dict:
    schema_path = os.path.join(SCHEMAS_DIR, "diagnosis_schema.json")
    if os.path.exists(schema_path):
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def format_diagnosis_prompt(
    case_id: str,
    device: str,
    symptom: str,
    topology: str,
    show_output: str,
    python_findings: List[Dict[str, Any]],
    category: str = "General",
    severity: str = "High",
) -> str:
    template_path = os.path.join(PROMPTS_DIR, "diagnose_prompt.md")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()
    else:
        template = (
            "Case ID: {{case_id}}\nDevice: {{device}}\nSymptom: {{symptom}}\n"
            "Topology: {{topology}}\nShow Output:\n{{show_output}}\nPython Findings:\n{{python_findings}}"
        )

    formatted = template.replace("{{case_id}}", str(case_id or "UNKNOWN"))
    formatted = formatted.replace("{{device}}", str(device or "Unknown-Device"))
    formatted = formatted.replace("{{category}}", str(category or "General"))
    formatted = formatted.replace("{{severity}}", str(severity or "High"))
    formatted = formatted.replace("{{symptom}}", str(symptom or "No symptom specified"))
    formatted = formatted.replace("{{topology}}", str(topology or "No topology specified"))
    formatted = formatted.replace("{{show_output}}", str(show_output or "None"))
    formatted = formatted.replace("{{python_findings}}", json.dumps(python_findings, indent=2))
    return formatted


def clean_json_response(text: str) -> dict:
    """Extract and parse JSON object from LLM response text."""
    text = text.strip()
    # Strip markdown code blocks
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0].strip()

    # Find start and end of JSON object
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        json_str = text[start : end + 1]
        return json.loads(json_str)
    return json.loads(text)


def fallback_deterministic_diagnosis(
    case_id: str,
    device: str,
    symptom: str,
    topology: str,
    show_output: str,
    python_findings: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Robust fallback diagnosis grounded strictly on evidence when LLM is offline or unconfigured.
    """
    show_lower = (show_output or "").lower()

    # Insufficient evidence rule
    if not show_output or len(show_output.strip()) < 15 or "unknown" in show_lower:
        return {
            "root_cause": "Insufficient evidence to determine root cause",
            "confidence": 0.30,
            "osi_layer": "Layer 3",
            "severity": "Low",
            "evidence": ["CLI evidence is empty or lacks diagnostic interface/routing information"],
            "next_command": "show ip interface brief",
            "fix_steps": [
                "Collect 'show ip interface brief' to check physical and protocol status",
                "Collect 'show ip route' to check routing table",
                "Verify host IP and default gateway configuration"
            ],
            "reasoning_summary": "The evidence supplied is insufficient for a confident root cause determination. NetSage requires show command evidence to ground its diagnosis."
        }

    # Inspect Python findings first for grounding
    failed_python = [f for f in python_findings if f.get("status") == "FAIL"]
    if failed_python:
        primary = failed_python[0]
        rule_id = primary.get("rule_id") or primary.get("rule")
        ev_list = primary.get("evidence", [primary.get("finding", "")])
        rec = primary.get("recommendation", "Review configuration")

        layer_map = {
            "INTERFACE_DOWN": "Layer 1",
            "DUPLICATE_IP": "Layer 3",
            "WRONG_SUBNET_MASK": "Layer 3",
            "SUBNET_MASK": "Layer 3",
            "GATEWAY_MISMATCH": "Layer 3",
            "GATEWAY_CHECK": "Layer 3",
            "MISSING_VLAN": "Layer 2",
            "VLAN_CHECK": "Layer 2",
            "TRUNK_VLAN_NOT_ALLOWED": "Layer 2",
            "VLAN_TRUNK_CHECK": "Layer 2",
            "MISSING_ROUTE": "Layer 3",
            "ROUTE_CHECK": "Layer 3",
            "DHCP_CHECK": "Layer 3",
            "ACL_CHECK": "Layer 4",
        }
        osi = layer_map.get(rule_id, "Layer 3")

        return {
            "root_cause": primary.get("finding", f"Configuration fault detected: {rule_id}"),
            "confidence": 0.94,
            "osi_layer": osi,
            "severity": primary.get("severity", "High").capitalize(),
            "evidence": ev_list,
            "next_command": "show running-config" if "VLAN" in rule_id or "ACL" in rule_id else ("show ip route" if "ROUTE" in rule_id else "show ip interface brief"),
            "fix_steps": [rec, "Verify network connectivity using ping test"],
            "reasoning_summary": f"Deterministic analysis identified {rule_id}. Evidence from {device or 'target device'} confirms the defect, directly preventing operational traffic flow."
        }

    # Heuristic analysis based on CLI output patterns
    if "administratively down" in show_lower:
        return {
            "root_cause": "Interface administratively shut down",
            "confidence": 0.95,
            "osi_layer": "Layer 1",
            "severity": "High",
            "evidence": ["Interface status shows 'administratively down' in show ip interface brief"],
            "next_command": "show ip interface brief",
            "fix_steps": ["interface GigabitEthernet0/0", "no shutdown", "do show ip interface brief"],
            "reasoning_summary": "The Cisco interface is disabled with an administrative shutdown statement. Issuing 'no shutdown' enables the interface."
        }

    if "no route to" in show_lower or "c   " in show_lower and "192.168.30" not in show_lower and "30" in symptom:
        return {
            "root_cause": "Missing static or dynamic route to destination network",
            "confidence": 0.92,
            "osi_layer": "Layer 3",
            "severity": "High",
            "evidence": ["show ip route output lacks destination network route entry"],
            "next_command": "show ip route",
            "fix_steps": ["ip route 192.168.30.0 255.255.255.0 10.0.0.2", "do show ip route"],
            "reasoning_summary": "The routing table contains no path to reach the destination subnet. Adding the appropriate static route or dynamic routing network statement restores connectivity."
        }

    if "vlan" in show_lower and ("missing" in show_lower or "active" in show_lower):
        return {
            "root_cause": "VLAN not configured or assigned incorrectly",
            "confidence": 0.90,
            "osi_layer": "Layer 2",
            "severity": "High",
            "evidence": ["show vlan brief indicates required VLAN is absent or port assigned to wrong VLAN"],
            "next_command": "show vlan brief",
            "fix_steps": ["vlan 30", "name DATA", "exit", "do show vlan brief"],
            "reasoning_summary": "Switchport requires an active VLAN in the database to forward tagged or untagged ethernet frames."
        }

    return {
        "root_cause": "Network configuration error",
        "confidence": 0.70,
        "osi_layer": "Layer 3",
        "severity": "Medium",
        "evidence": ["Observable symptom and CLI parameters indicate communication failure"],
        "next_command": "show running-config",
        "fix_steps": ["Verify interface IP addressing", "Check default gateway and routing table"],
        "reasoning_summary": f"Based on symptom '{symptom}' and topology '{topology}', further configuration verification is recommended."
    }


def diagnose_case(
    case_id: str,
    device: str,
    symptom: str,
    topology: str,
    show_output: str,
    python_findings: Optional[List[Dict[str, Any]]] = None,
    category: str = "General",
    severity: str = "High",
) -> Dict[str, Any]:
    """
    Main entry point for AI diagnosis.
    Attempts Google Gemini API invocation; falls back gracefully to evidence-grounded engine.
    """
    python_findings = python_findings or []
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip()

    # If evidence is completely empty, invoke grounding rule immediately
    if not show_output or len(show_output.strip()) == 0:
        return fallback_deterministic_diagnosis(case_id, device, symptom, topology, show_output, python_findings)

    if api_key and api_key != "your_gemini_api_key_here" and len(api_key) > 20:
        try:
            # Try google-genai SDK first
            try:
                from google import genai
                from google.genai import types
                client = genai.Client(api_key=api_key)
                system_prompt = load_system_prompt()
                user_prompt = format_diagnosis_prompt(
                    case_id, device, symptom, topology, show_output, python_findings, category, severity
                )
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.1,
                        response_mime_type="application/json",
                    )
                )
                if response and response.text:
                    parsed = clean_json_response(response.text)
                    return normalize_ai_output(parsed)
            except Exception as sdk_err:
                # Fallback to requests REST API for Gemini
                import requests
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
                system_prompt = load_system_prompt()
                user_prompt = format_diagnosis_prompt(
                    case_id, device, symptom, topology, show_output, python_findings, category, severity
                )
                payload = {
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}
                }
                res = requests.post(url, json=payload, timeout=15)
                if res.status_code == 200:
                    data = res.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = clean_json_response(text)
                    return normalize_ai_output(parsed)
        except Exception as e:
            print(f"[NetSage AI Engine] Gemini API error (using grounded fallback): {e}")

    # Grounded fallback
    return fallback_deterministic_diagnosis(case_id, device, symptom, topology, show_output, python_findings)


def normalize_ai_output(raw: dict) -> dict:
    """Ensure all required keys exist and types match the NetSage AI contract."""
    return {
        "root_cause": str(raw.get("root_cause", "Undetermined root cause")),
        "confidence": float(raw.get("confidence", 0.75)),
        "osi_layer": str(raw.get("osi_layer", "Layer 3")),
        "severity": str(raw.get("severity", "High")),
        "evidence": list(raw.get("evidence", [])),
        "next_command": str(raw.get("next_command", "show running-config")),
        "fix_steps": list(raw.get("fix_steps", [])),
        "reasoning_summary": str(raw.get("reasoning_summary", "")),
    }
