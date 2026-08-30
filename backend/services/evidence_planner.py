"""
Evidence Planner Service — NetSage AI
Decides what information is missing and chooses the next high-value targeted question or CLI evidence request (Section 5 & 6).
"""
from typing import Dict, Any, Optional
import re


class EvidencePlanner:

    @classmethod
    def plan_next_step(cls, case_data: Dict[str, Any], python_findings: list) -> Dict[str, Any]:
        """
        Evaluates the current state, accumulated evidence, and rule findings to decide:
        1. If sufficient evidence exists -> triggers diagnosis.
        2. If more evidence is required -> generates the single most high-value next question/command.
        """
        symptom = (case_data.get("symptom") or "").lower()
        evidence_list = case_data.get("evidence_list", [])
        messages = case_data.get("messages", [])

        # Gather all text spoken so far and all CLI commands submitted
        user_texts = " ".join([m.get("text", "") for m in messages if m.get("role") == "user"]).lower()
        commands_collected = [e.get("command", "").lower() for e in evidence_list]
        raw_outputs = " ".join([e.get("output", "") for e in evidence_list]).lower()

        # ─── Check 1: Do we already have definitive Python Rule failures? ──────
        if python_findings:
            # We have high-confidence deterministic evidence
            return {
                "has_sufficient_evidence": True,
                "rationale": f"Internal deterministic engine flagged: {', '.join([f.get('rule_id', 'FAULT') for f in python_findings])}.",
                "target_device": None,
                "suggested_command": None,
                "question_text": "I have collected sufficient evidence to form a diagnostic recommendation."
            }

        # ─── Check 2: Duplicate IP suspected from conversation ────────────────
        if "duplicate" in symptom or "conflict" in symptom or "disconnect" in symptom or "unstable" in symptom:
            if not any("ip" in cmd for cmd in commands_collected) and not any(re.search(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', m.get("text", "")) for m in messages if m.get("role") == "user"):
                return {
                    "has_sufficient_evidence": False,
                    "rationale": "Network instability / disconnects often point to IP conflict. Need IP address configuration.",
                    "target_device": "End Hosts",
                    "suggested_command": "ipconfig",
                    "question_text": "This can happen with duplicate addressing. Please paste the IP configuration (`ipconfig`) of the affected PCs."
                }

        # ─── Check 3: Interface / Physical state ──────────────────────────────
        if ("down" in symptom or "link" in symptom or "cable" in symptom or "port" in symptom) and not any("interface" in cmd for cmd in commands_collected):
            return {
                "has_sufficient_evidence": False,
                "rationale": "Physical or administrative interface status should be verified first.",
                "target_device": "Router / Switch",
                "suggested_command": "show ip interface brief",
                "question_text": "Let's check the physical and administrative link status. Please run and paste the output of `show ip interface brief` on the connected router or switch."
            }

        # ─── Check 4: Gateway Connectivity ───────────────────────────────────
        gateway_ping_known = any(kw in user_texts for kw in ["gateway ping works", "gateway works", "ping gateway", "can ping gateway", "gateway is reachable", "ping 192.168", "gateway ok"])
        
        if not gateway_ping_known and not evidence_list and len(messages) <= 2:
            return {
                "has_sufficient_evidence": False,
                "rationale": "Start with a high-information question to separate local host issues from network path issues.",
                "target_device": "Client PC",
                "suggested_command": "ping <default-gateway>",
                "question_text": "Let's narrow down the fault domain. Is the client PC able to ping its local default gateway?"
            }

        # ─── Check 5: If Gateway is reachable, inspect Routing or ACLs ─────────
        if ("show ip route" not in commands_collected) and ("route" in symptom or "server" in symptom or "remote" in symptom or "reach" in symptom or gateway_ping_known):
            if not any("show ip route" in cmd for cmd in commands_collected):
                return {
                    "has_sufficient_evidence": False,
                    "rationale": "Gateway is reachable, so the fault is along the routing/switching path. Need router routing table.",
                    "target_device": "Router (e.g. R1)",
                    "suggested_command": "show ip route",
                    "question_text": "Good. That confirms local Layer 2/3 connectivity to the gateway. Please open the router connected to this PC (e.g. R1) and paste the output of `show ip route`."
                }

        # ─── Check 6: VLAN / Trunking issues ──────────────────────────────────
        if ("vlan" in symptom or "switch" in symptom or "broadcast" in symptom) and not any("vlan" in cmd for cmd in commands_collected):
            return {
                "has_sufficient_evidence": False,
                "rationale": "VLAN/trunk misconfiguration suspected.",
                "target_device": "Switch (e.g. SW1)",
                "suggested_command": "show vlan brief",
                "question_text": "Please provide the VLAN configuration of the switch. Run `show vlan brief` on SW1 and paste the output here."
            }

        # ─── Check 7: If evidence is present but not yet diagnosed ───────────
        if len(evidence_list) >= 1 or len(raw_outputs) > 30:
            return {
                "has_sufficient_evidence": True,
                "rationale": "Sufficient CLI evidence has been gathered for analysis.",
                "target_device": None,
                "suggested_command": None,
                "question_text": "I have received the CLI output. Let me analyze it against our network verification rules."
            }

        # Default fallback question
        return {
            "has_sufficient_evidence": False,
            "rationale": "Initial symptom known, requesting foundational device configuration.",
            "target_device": "Connected Router / Switch",
            "suggested_command": "show ip interface brief",
            "question_text": "Could you provide the output of `show ip interface brief` or `show running-config` from the nearest network device?"
        }
