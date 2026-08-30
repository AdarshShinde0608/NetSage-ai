"""
AI Service — NetSage AI
Fully Gemini-powered using google-genai v2 SDK (multi-turn chat with history).
Uses google.genai.Client for all Gemini calls.
"""
import json
from typing import Dict, Any, List, Optional
from ..core.config import get_settings


def _get_genai_client(api_key: str):
    """Create and return a google.genai Client instance."""
    from google import genai
    return genai.Client(api_key=api_key)


def _genai_available() -> bool:
    try:
        from google import genai  # noqa
        return True
    except ImportError:
        return False


class AIService:

    @classmethod
    def generate_conversational_reply(
        cls,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        case_context: Dict[str, Any],
        python_findings: List[Dict[str, Any]],
        system_instruction: Optional[str] = None,
        requested_model: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a natural, contextual conversational reply using Gemini multi-turn chat.

        Returns:
          reply, is_fault_case, should_collect_evidence, suggested_command,
          target_device, ready_for_diagnosis, suggested_followups
        """
        settings = get_settings()
        evidence_list = case_context.get("evidence_list", [])

        # ── If CLI evidence already in DB → trigger diagnosis immediately ──────
        if evidence_list or python_findings:
            return {
                "reply": "I've collected the CLI evidence. Running analysis through the network rule engine now...",
                "is_fault_case": True,
                "should_collect_evidence": False,
                "suggested_command": None,
                "target_device": None,
                "ready_for_diagnosis": True,
                "suggested_followups": [],
            }

        # ── Gemini multi-turn conversation ────────────────────────────────────
        if not _genai_available():
            return cls._no_gemini_fallback()

        if not settings.is_gemini_configured():
            return cls._no_api_key_reply()

        try:
            from google import genai
            from google.genai import types

            client = _get_genai_client(settings.gemini_api_key)

            # Build personalized system instruction if not provided
            if not system_instruction:
                from .personalization_service import PersonalizationService
                skill = PersonalizationService.detect_skill_level(conversation_history)
                topology = PersonalizationService.extract_topology(
                    conversation_history, case_context.get("topology", "")
                )
                system_instruction = PersonalizationService.build_system_instruction(skill, topology)

            # Add rule engine findings and symptom to the message if relevant
            extra_context = ""
            if python_findings:
                rules_hit = ", ".join([f.get("rule_id", "CHECK") for f in python_findings])
                extra_context += f"\n\n[Internal Rule Engine flagged: {rules_hit}]"
            symptom = case_context.get("symptom", "")
            if symptom and symptom not in ("Troubleshooting session started", user_message):
                extra_context += f"\n\n[Case symptom: {symptom}]"

            # Build conversation history for Gemini
            # google-genai v2 uses Content objects
            history_contents = []
            for msg in conversation_history[:-1]:  # exclude last (current user message)
                role = "user" if msg.get("role") == "user" else "model"
                text = msg.get("text", "").strip()
                if text:
                    history_contents.append(
                        types.Content(role=role, parts=[types.Part(text=text)])
                    )

            # Candidate models list with working fallbacks
            candidate_models = [
                requested_model,
                settings.gemini_model,
                "gemini-3.5-flash",
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
                "gemini-3-flash-preview",
                "gemini-3.6-flash",
                "gemini-3.7-flash",
            ]
            seen_models = set()
            models_to_try = [m for m in candidate_models if m and not (m in seen_models or seen_models.add(m))]

            reply_text = None
            used_model = None

            for model_name in models_to_try:
                try:
                    chat = client.chats.create(
                        model=model_name,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=0.7,
                            max_output_tokens=8192,
                        ),
                        history=history_contents,
                    )
                    response = chat.send_message(user_message + extra_context)
                    if response and response.text:
                        reply_text = response.text.strip()
                        used_model = model_name
                        break
                except Exception as model_err:
                    print(f"[AIService] Model {model_name} failed: {model_err}")
                    continue

            if not reply_text:
                return cls._fallback_conversational_reply(user_message, conversation_history, case_context, python_findings)

            # ── Parse reply for metadata signals ──────────────────────────────
            reply_lower = reply_text.lower()

            should_collect = any(phrase in reply_lower for phrase in [
                "paste the output", "run the following", "please run",
                "could you paste", "provide the output", "share the output",
                "please provide", "copy and paste", "paste it here",
            ])

            suggested_command = None
            command_map = {
                "show ip route": ["show ip route"],
                "show ip interface brief": ["show ip interface brief", "show int brief"],
                "show vlan brief": ["show vlan brief"],
                "show interfaces trunk": ["show interfaces trunk", "show int trunk"],
                "show access-lists": ["show access-lists", "show ip access-lists"],
                "show running-config": ["show running-config", "show run"],
                "show ip dhcp binding": ["show ip dhcp binding", "show dhcp"],
                "ipconfig": ["ipconfig"],
                "ping": ["ping "],
            }
            for cmd, patterns in command_map.items():
                if any(p in reply_lower for p in patterns):
                    suggested_command = cmd
                    break

            target_device = None
            for dev in ["R1", "R2", "SW1", "SW2", "PC1", "PC2", "Server1", "Router1", "Switch1"]:
                if dev.lower() in reply_lower:
                    target_device = dev
                    break

            is_fault = (
                bool(symptom) or
                any(kw in reply_lower for kw in [
                    "let's isolate", "troubleshoot", "fault", "diagnose",
                    "narrowing down", "check the", "verify", "confirm"
                ])
            )

            # Generate suggested follow-ups
            suggested_followups = cls._generate_followups(client, settings.gemini_model, reply_text)

            return {
                "reply": reply_text,
                "is_fault_case": is_fault,
                "should_collect_evidence": should_collect,
                "suggested_command": suggested_command,
                "target_device": target_device,
                "ready_for_diagnosis": False,
                "suggested_followups": suggested_followups,
            }

        except Exception as e:
            print(f"[AIService] Gemini error: {e}")
            return cls._fallback_conversational_reply(user_message, conversation_history, case_context, python_findings)

    @classmethod
    def _generate_followups(cls, client, model_name: str, reply_text: str) -> List[str]:
        """Ask Gemini for 2-3 short suggested follow-up replies the user might send."""
        try:
            from google.genai import types
            prompt = (
                f"Given this assistant message:\n\"{reply_text[:500]}\"\n\n"
                "Generate exactly 3 short suggested follow-up messages a user might send next. "
                "Return ONLY a JSON array of strings. Max 8 words each. "
                "Make them natural next steps or quick clarifications. "
                'Example: ["Gateway ping works fine", "Show me the fix commands", "What is a default route?"]'
            )
            # Try model_name or fallback to gemini-3.5-flash
            for m in [model_name, "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
                try:
                    response = client.models.generate_content(
                        model=m,
                        contents=prompt,
                        config={"response_mime_type": "application/json"},
                    )
                    text = response.text.strip()
                    parsed = json.loads(text)
                    if isinstance(parsed, list):
                        return [str(s) for s in parsed[:3]]
                except Exception:
                    continue
        except Exception:
            pass
        return []

    @classmethod
    def generate_diagnosis(
        cls,
        case_data: Dict[str, Any],
        python_findings: list,
        system_instruction: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Produce a schema-constrained AI diagnosis using Gemini structured JSON output."""
        settings = get_settings()
        case_id = case_data.get("case_id", "NET-001")
        symptom = case_data.get("symptom", "")
        evidence_list = case_data.get("evidence_list", [])
        combined_evidence = "\n\n".join([
            f"[{e.get('device', 'Device')} — {e.get('command', 'CLI')}]\n{e.get('output', '')}"
            for e in evidence_list
        ]) or case_data.get("show_output", "")

        if _genai_available() and settings.is_gemini_configured():
            try:
                client = _get_genai_client(settings.gemini_api_key)

                prompt = f"""Diagnose this Cisco Packet Tracer network fault. Return ONLY valid JSON — no markdown.

Case ID: {case_id}
Symptom: {symptom}
Topology: {case_data.get('topology', 'Not specified')}
Deterministic Rule Engine Findings:
{json.dumps([{"rule": f.get("rule_id",""), "status": f.get("status",""), "evidence": f.get("evidence","")} for f in python_findings], indent=2)}

CLI Evidence:
{combined_evidence}

Return this exact JSON schema:
{{
  "case_id": "{case_id}",
  "status": "READY_FOR_HUMAN_REVIEW",
  "root_cause": "Precise specific root cause in one sentence",
  "confidence": 0.94,
  "osi_layer": "Layer 3",
  "severity": "High",
  "evidence": ["Direct CLI citation proving root cause"],
  "python_findings": {json.dumps([f.get("rule_id","") for f in python_findings])},
  "next_command": "Best verification command",
  "fix_steps": ["Step 1...", "Step 2...", "Step 3..."],
  "explanation": "Plain English explanation of why this caused the fault and how the fix resolves it",
  "needs_more_information": false
}}"""

                candidate_models = [
                    settings.gemini_model,
                    "gemini-3.5-flash",
                    "gemini-3.5-flash-lite",
                    "gemini-3.1-flash-lite",
                    "gemini-3-flash-preview",
                    "gemini-3.6-flash",
                    "gemini-3.7-flash",
                ]
                seen_models = set()
                models_to_try = [m for m in candidate_models if m and not (m in seen_models or seen_models.add(m))]

                for model_name in models_to_try:
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=prompt,
                            config={"response_mime_type": "application/json"},
                        )
                        if response and response.text:
                            text = response.text.strip()
                            parsed = json.loads(text)
                            parsed["case_id"] = case_id
                            parsed["status"] = "READY_FOR_HUMAN_REVIEW"

                            rc = parsed.get("root_cause", "")
                            if isinstance(rc, list):
                                parsed["root_cause"] = " | ".join(str(x) for x in rc)
                            elif isinstance(rc, dict):
                                parsed["root_cause"] = json.dumps(rc)
                            else:
                                parsed["root_cause"] = str(rc)

                            return parsed
                    except Exception as model_err:
                        print(f"[AIService] Diagnosis model {model_name} failed: {model_err}")
                        continue
            except Exception as e:
                print(f"[AIService] Diagnosis error: {e}")

        return cls._fallback_diagnosis(case_data, python_findings, combined_evidence)

    @classmethod
    def interpret_topology(cls, topology_text: str) -> Dict[str, Any]:
        """Interpret a plain-text topology description using Gemini."""
        settings = get_settings()
        if not (_genai_available() and settings.is_gemini_configured()):
            return {"error": "Gemini not configured", "summary": topology_text}
        try:
            client = _get_genai_client(settings.gemini_api_key)
            prompt = f"""Interpret this Cisco Packet Tracer lab topology and return JSON:
"{topology_text}"

Return:
{{
  "devices": [{{"name": "PC1", "type": "End Host", "ip": "192.168.1.1/24"}}],
  "connections": [{{"from": "PC1", "to": "SW1", "cable": "straight-through"}}],
  "subnets": ["192.168.1.0/24"],
  "likely_fault_areas": ["Missing default route", "Wrong subnet mask"],
  "suggested_show_commands": ["show ip route", "show ip interface brief"],
  "topology_summary": "One sentence plain English summary"
}}"""
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(response.text)
        except Exception as e:
            return {"error": str(e), "summary": topology_text}

    @classmethod
    def suggest_commands(cls, symptom: str, topology_context: str = "") -> Dict[str, Any]:
        """Suggest the most diagnostic show commands for a given symptom."""
        settings = get_settings()
        if not (_genai_available() and settings.is_gemini_configured()):
            return {
                "commands": [
                    {"command": "show ip route", "device": "Router", "reason": "Check routing table for missing routes"},
                    {"command": "show ip interface brief", "device": "Router/Switch", "reason": "Check interface up/down states"},
                    {"command": "ipconfig", "device": "PC", "reason": "Verify PC IP address and default gateway"},
                ]
            }
        try:
            client = _get_genai_client(settings.gemini_api_key)
            prompt = f"""For this Cisco Packet Tracer network symptom:
Symptom: "{symptom}"
Topology: "{topology_context}"

Suggest the 3-5 most diagnostic Cisco commands. Return JSON:
{{
  "commands": [{{"command": "show ip route", "device": "R1", "reason": "Why this helps"}}],
  "troubleshooting_hypothesis": "Initial hypothesis",
  "osi_layer_focus": "Layer X — reason"
}}"""
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(response.text)
        except Exception as e:
            return {"error": str(e), "commands": []}

    @classmethod
    def _fallback_diagnosis(cls, case_data, python_findings, evidence):
        case_id = case_data.get("case_id", "NET-001")
        symptom = case_data.get("symptom", "Network connectivity failure")
        if python_findings:
            primary = python_findings[0]
            rule_id = primary.get("rule_id", "RULE_CHECK")
            desc = primary.get("description") or primary.get("evidence") or "Rule check failed."
            fix = primary.get("suggested_fix") or "Apply standard Cisco IOS configuration."
            osi = "Layer 2" if any(k in rule_id for k in ["VLAN","TRUNK"]) else ("Layer 1" if "INTERFACE" in rule_id else ("Layer 4" if "ACL" in rule_id else "Layer 3"))
            return {
                "case_id": case_id, "status": "READY_FOR_HUMAN_REVIEW",
                "root_cause": desc, "confidence": 0.92, "osi_layer": osi,
                "severity": primary.get("severity", "High"),
                "evidence": [f"Rule {rule_id}: {desc}"],
                "python_findings": [f.get("rule_id","") for f in python_findings],
                "next_command": "show ip route" if "ROUTE" in rule_id else "show ip interface brief",
                "fix_steps": ["Open Cisco Packet Tracer", f"Execute: {fix}", "Verify with ping"],
                "explanation": f"Python rule engine found {rule_id}. {desc}",
                "needs_more_information": False,
            }
        return {
            "case_id": case_id, "status": "READY_FOR_HUMAN_REVIEW",
            "root_cause": f"Configuration fault for: {symptom}",
            "confidence": 0.80, "osi_layer": "Layer 3", "severity": "Medium",
            "evidence": [f"Symptom: {symptom}"],
            "python_findings": ["GENERAL_CHECK"],
            "next_command": "show running-config",
            "fix_steps": ["Inspect device running configuration", "Correct misconfigured parameters", "Verify"],
            "explanation": "Gemini API not available. Fallback diagnosis based on symptom and rule engine.",
            "needs_more_information": False,
        }

    @classmethod
    def _no_gemini_fallback(cls):
        return {
            "reply": "⚠️ Gemini SDK not found. Run: `pip install google-genai`",
            "is_fault_case": False, "should_collect_evidence": False,
            "suggested_command": None, "target_device": None,
            "ready_for_diagnosis": False, "suggested_followups": [],
        }

    @classmethod
    def _no_api_key_reply(cls, user_message: str = "", conversation_history: list = None, case_context: dict = None, python_findings: list = None):
        return cls._fallback_conversational_reply(user_message, conversation_history or [], case_context or {}, python_findings or [])

    @classmethod
    def _fallback_conversational_reply(
        cls,
        user_message: str,
        history: List[Dict[str, str]],
        case_context: Dict[str, Any],
        python_findings: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Smart fallback for when Gemini is offline or unavailable.
        Mirrors the TYPE A / TYPE B / TYPE C intent classification from the system instruction.
        """
        msg = user_message.lower().strip()
        evidence_list = case_context.get("evidence_list", [])
        commands_done = [e.get("command", "").lower() for e in evidence_list]

        # ── 0. CLI evidence ready → trigger diagnosis ──────────────────────────
        if evidence_list or python_findings:
            return {
                "reply": "I have your CLI evidence. Running analysis through the rule engine...",
                "is_fault_case": True,
                "should_collect_evidence": False,
                "suggested_command": None,
                "target_device": None,
                "ready_for_diagnosis": True,
                "suggested_followups": []
            }

        # ── TYPE A — HOW-TO / TUTORIAL / LEARNING ─────────────────────────────
        # Detect requests that are asking for instructions, guidance, or explanation.
        # These must NEVER be treated as fault reports.
        tutorial_signals = [
            "help me", "assist me", "show me how", "how to", "how do i", "how do you",
            "how can i", "teach me", "demonstrate", "explain", "what is", "what are",
            "guide me", "walk me through", "steps to", "steps for", "need to set up",
            "need to configure", "need to create", "want to learn", "want to build",
            "i want to", "i need to", "i would like to", "can you show", "can you help",
            "can you explain", "tell me about", "tell me how"
        ]
        is_tutorial = any(kw in msg for kw in tutorial_signals)

        # ── Specific tutorial topics ───────────────────────────────────────────
        if is_tutorial and any(kw in msg for kw in ["star topology", "star network", "star"]):
            return {
                "reply": (
                    "Here's how to demonstrate a **Star Topology** in Cisco Packet Tracer:\n\n"
                    "**Devices you need:**\n"
                    "- 1 × Switch (e.g. Cisco 2960)\n"
                    "- 3-5 × PCs (or as many as you like)\n\n"
                    "**Steps:**\n"
                    "1. Open Packet Tracer → drag a **Switch** to the center of the workspace\n"
                    "2. Drag 3-5 **PCs** around the switch (this forms the star shape)\n"
                    "3. Use **Copper Straight-Through** cables to connect each PC to the switch\n"
                    "4. Click each PC → **Desktop** tab → **IP Configuration**\n"
                    "   - PC1: `192.168.1.1` / `255.255.255.0`\n"
                    "   - PC2: `192.168.1.2` / `255.255.255.0`\n"
                    "   - PC3: `192.168.1.3` / `255.255.255.0` (and so on)\n"
                    "5. Test: PC1 → Desktop → Command Prompt → `ping 192.168.1.2`\n\n"
                    "In a star topology, **all devices connect to a central switch**. "
                    "If the switch fails, all devices lose connectivity — that's its key disadvantage. ⭐\n\n"
                    "Do you want me to walk you through any step in more detail?"
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["How to add a router?", "What is bus topology?", "How to test with ping?"]
            }

        if is_tutorial and any(kw in msg for kw in ["bus topology", "ring topology", "mesh topology"]):
            topology_name = "Bus" if "bus" in msg else ("Ring" if "ring" in msg else "Mesh")
            return {
                "reply": (
                    f"I can help you set up a **{topology_name} Topology** in Cisco Packet Tracer!\n\n"
                    "Here are the general steps:\n"
                    "1. Open Packet Tracer and place your devices on the workspace\n"
                    "2. Connect devices according to the topology pattern\n"
                    "3. Configure IPs on each device (PC: Desktop → IP Configuration)\n"
                    "4. Test with `ping` from the Command Prompt\n\n"
                    f"Could you tell me how many PCs/devices you want in your {topology_name} topology? "
                    "I'll give you the exact steps."
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["3 PCs", "5 PCs", "Show me with a switch"]
            }

        if is_tutorial and any(kw in msg for kw in ["static route", "ip route", "routing", "add route"]):
            return {
                "reply": (
                    "Here's how to configure a **static route** on a Cisco router in Packet Tracer:\n\n"
                    "1. Click the router → **CLI** tab\n"
                    "2. Enter privileged mode:\n"
                    "   ```\n"
                    "   enable\n"
                    "   configure terminal\n"
                    "   ```\n"
                    "3. Add the static route:\n"
                    "   ```\n"
                    "   ip route <destination-network> <subnet-mask> <next-hop-ip>\n"
                    "   ```\n"
                    "   Example: `ip route 192.168.30.0 255.255.255.0 10.0.0.2`\n"
                    "4. Verify: `show ip route`\n\n"
                    "Replace the addresses with your actual network details. What's your topology?"
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["Show me an example topology", "What is next-hop?", "How to verify the route?"]
            }

        if is_tutorial and any(kw in msg for kw in ["vlan", "inter-vlan", "trunk", "access port"]):
            return {
                "reply": (
                    "Here's how to configure **VLANs** in Cisco Packet Tracer:\n\n"
                    "**On the Switch (CLI):**\n"
                    "```\n"
                    "enable\n"
                    "configure terminal\n"
                    "vlan 10\n"
                    " name SALES\n"
                    "vlan 20\n"
                    " name HR\n"
                    "exit\n"
                    "```\n\n"
                    "**Assign ports to VLANs:**\n"
                    "```\n"
                    "interface FastEthernet0/1\n"
                    " switchport mode access\n"
                    " switchport access vlan 10\n"
                    "```\n\n"
                    "**Verify:** `show vlan brief`\n\n"
                    "Would you like to also configure inter-VLAN routing so the VLANs can communicate?"
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["Yes, configure inter-VLAN routing", "How to set up trunk port?", "Show full example"]
            }

        if is_tutorial and any(kw in msg for kw in ["connect two pcs", "connect 2 pcs", "two pcs", "crossover", "direct connection", "without switch"]):
            return {
                "reply": (
                    "To connect **two PCs directly** in Cisco Packet Tracer:\n\n"
                    "1. Drag **2 PCs** onto the workspace\n"
                    "2. Select **Copper Cross-Over** cable (⚡ crossover, not straight-through)\n"
                    "3. Connect: PC1's **FastEthernet0** → PC2's **FastEthernet0**\n"
                    "4. Configure PC1: Desktop → IP Configuration\n"
                    "   - IP: `192.168.1.1` | Mask: `255.255.255.0`\n"
                    "5. Configure PC2: Desktop → IP Configuration\n"
                    "   - IP: `192.168.1.2` | Mask: `255.255.255.0`\n"
                    "6. Test: PC1 → Desktop → Command Prompt → `ping 192.168.1.2`\n\n"
                    "You should see `Reply from 192.168.1.2` when it works! ✅"
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["Ping successful!", "Ping timed out — help!", "How to add a switch now?"]
            }

        if is_tutorial and any(kw in msg for kw in ["dhcp", "dhcp server", "automatic ip"]):
            return {
                "reply": (
                    "Here's how to configure a **DHCP server** on a Cisco router in Packet Tracer:\n\n"
                    "```\n"
                    "enable\n"
                    "configure terminal\n"
                    "ip dhcp pool MY_POOL\n"
                    " network 192.168.1.0 255.255.255.0\n"
                    " default-router 192.168.1.1\n"
                    " dns-server 8.8.8.8\n"
                    "ip dhcp excluded-address 192.168.1.1 192.168.1.10\n"
                    "```\n\n"
                    "Then on each **PC**: Desktop → IP Configuration → select **DHCP**.\n"
                    "The PC should automatically receive an IP from the pool. Verify with `ipconfig`."
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["PC not getting IP", "How to verify DHCP binding?", "Add DNS server"]
            }

        # General tutorial/how-to: not a specific topic but clearly asking for guidance
        if is_tutorial:
            topic = user_message.strip()
            return {
                "reply": (
                    f"I'd be happy to help you with **{topic}**!\n\n"
                    "Could you give me a bit more detail so I can provide exact steps?\n"
                    "For example:\n"
                    "- How many devices are in your lab?\n"
                    "- Which Cisco device models are you using?\n"
                    "- What is the end goal? (e.g. two PCs communicating, internet access, etc.)\n\n"
                    "Once I know your setup, I'll walk you through it step by step. 🎯"
                ),
                "is_fault_case": False, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["Star topology with 4 PCs", "Router to switch to 2 PCs", "Two routers connected"]
            }

        # ── TYPE B — FAULT / PROBLEM REPORT ───────────────────────────────────
        # Only triggered by explicit fault keywords — NOT by `symptom` being set
        fault_keywords = [
            "cannot ping", "can't ping", "not reachable", "not working", "doesn't work",
            "not responding", "no internet", "no connectivity", "fails", "failure",
            "packet loss", "timed out", "timeout", "down", "unreachable", "error",
            "broken", "issue with", "problem with", "administratively down",
            "can not reach", "cannot reach", "unable to reach", "unable to ping"
        ]
        is_fault = any(kw in msg for kw in fault_keywords)

        if is_fault:
            return {
                "reply": (
                    "I understand you're experiencing a network connectivity issue. "
                    "Let's isolate the root cause step by step.\n\n"
                    "**Step 1 — Ping the local gateway:**\n"
                    "On the affected PC: Desktop → Command Prompt → `ping <your-gateway-ip>`\n\n"
                    "If you're not sure of the gateway IP, first run `ipconfig` on the PC.\n\n"
                    "Does the **gateway ping succeed or fail?**"
                ),
                "is_fault_case": True, "should_collect_evidence": False,
                "suggested_command": None, "target_device": None,
                "ready_for_diagnosis": False,
                "suggested_followups": ["Gateway ping works ✓", "Gateway ping fails ✗", "How to find my gateway IP?"]
            }

        # ── Gateway reachable response ─────────────────────────────────────────
        gateway_ok = any(kw in msg for kw in [
            "gateway ping works", "gateway works", "yes ping works", "ping successful",
            "100 percent", "it works", "!!!", "success rate is 100"
        ])
        if gateway_ok and "show ip route" not in " ".join(commands_done):
            return {
                "reply": (
                    "Gateway ping confirmed ✅ — Layer 1/2/3 to the local gateway is healthy.\n\n"
                    "Now let's check the **router's routing table**. Open R1 CLI:\n"
                    "```\n"
                    "enable\n"
                    "show ip route\n"
                    "```\n"
                    "Paste the output here and I'll check for missing routes."
                ),
                "is_fault_case": True, "should_collect_evidence": True,
                "suggested_command": "show ip route", "target_device": "R1",
                "ready_for_diagnosis": False,
                "suggested_followups": ["Paste show ip route output", "How to add a static route?"]
            }

        # ── Gateway failed response ────────────────────────────────────────────
        gateway_fail = any(kw in msg for kw in [
            "gateway fail", "no ping", "ping fail", "cannot ping gateway",
            "timed out", ".....", "0 percent", "request timed"
        ])
        if gateway_fail:
            return {
                "reply": (
                    "Gateway is unreachable ❌ — this is a **Layer 1, 2, or 3** issue.\n\n"
                    "Check the router/switch interface:\n"
                    "```\n"
                    "enable\n"
                    "show ip interface brief\n"
                    "```\n"
                    "Paste the output here. We're looking for interfaces showing `up / up` vs `down / down` or `administratively down`."
                ),
                "is_fault_case": True, "should_collect_evidence": True,
                "suggested_command": "show ip interface brief", "target_device": "Router",
                "ready_for_diagnosis": False,
                "suggested_followups": ["Paste show ip interface brief", "Interface is administratively down", "Check cable"]
            }

        # ── TYPE C — General greeting / conversation ───────────────────────────
        return {
            "reply": (
                "Hi! I'm **NetSage AI**, your Cisco Packet Tracer assistant. 👋\n\n"
                "I can help you with:\n"
                "- 🏗️ **Setting up topologies** — star, bus, ring, mesh\n"
                "- 🔧 **Troubleshooting** — connectivity issues, routing problems, VLAN faults\n"
                "- 📡 **CCNA concepts** — routing, switching, DHCP, ACLs, NAT\n"
                "- 📋 **CLI guidance** — exact Cisco IOS commands for any scenario\n\n"
                "What can I help you with today?"
            ),
            "is_fault_case": False, "should_collect_evidence": False,
            "suggested_command": None, "target_device": None,
            "ready_for_diagnosis": False,
            "suggested_followups": ["Help me build a star topology", "PC cannot reach server", "How to configure VLANs?"]
        }

