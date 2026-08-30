"""
Personalization Service — NetSage AI
Tracks per-session user context: skill level, lab topology, terminology preferences.
Adjusts Gemini system instructions accordingly.
"""
import re
from typing import Dict, Any, List, Optional


# ── Skill level keyword signals ──────────────────────────────────────────────
EXPERT_SIGNALS = [
    "ospf", "bgp", "eigrp", "isis", "mpls", "redistribution", "vrf", "stp",
    "rstp", "pvst", "802.1q", "summarization", "wildcard", "acl extended",
    "osi layer", "layer 2", "layer 3", "encapsulation", "spanning tree",
    "route-map", "prefix-list", "administrative distance"
]
BEGINNER_SIGNALS = [
    "i don't know", "i dont know", "what is", "how do i", "can you explain",
    "what does this mean", "i'm new", "i am new", "just started", "beginner",
    "confused", "don't understand", "do not understand", "help me understand"
]


class PersonalizationService:

    @staticmethod
    def detect_skill_level(messages: List[Dict[str, str]], explicit_level: Optional[str] = None) -> str:
        """
        Detect skill level from conversation messages.
        Returns: 'beginner' | 'intermediate' | 'expert'
        """
        if explicit_level and explicit_level in ("beginner", "intermediate", "expert"):
            return explicit_level

        combined = " ".join([m.get("text", "").lower() for m in messages if m.get("role") == "user"])

        expert_score = sum(1 for kw in EXPERT_SIGNALS if kw in combined)
        beginner_score = sum(1 for kw in BEGINNER_SIGNALS if kw in combined)

        if expert_score >= 2:
            return "expert"
        elif beginner_score >= 2:
            return "beginner"
        return "intermediate"

    @staticmethod
    def extract_topology(messages: List[Dict[str, str]], existing_topology: str = "") -> Dict[str, Any]:
        """
        Extract topology information from conversation history.
        Returns a dict with devices list, connections, and summary text.
        """
        combined = existing_topology + " " + " ".join([
            m.get("text", "") for m in messages if m.get("role") == "user"
        ])

        # Device name patterns: PC1, Router1, R1, SW1, Switch1, Server1, etc.
        device_pattern = re.compile(
            r'\b(PC\d*|Router\d*|R\d+|SW\d*|Switch\d*|Server\d*|S\d+|GW\d*|ISP\d*|Hub\d*|AP\d*)\b',
            re.IGNORECASE
        )
        devices_found = list(set(m.upper() for m in device_pattern.findall(combined)))

        # IP address mentions
        ip_pattern = re.compile(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?:/\d{1,2})?)\b')
        ips_found = list(set(ip_pattern.findall(combined)))

        # Topology keywords
        has_vlan = any(kw in combined.lower() for kw in ["vlan", "trunk", "access port"])
        has_routing = any(kw in combined.lower() for kw in ["route", "routing", "gateway", "ospf", "static route"])
        has_dhcp = "dhcp" in combined.lower()
        has_acl = "acl" in combined.lower() or "access-list" in combined.lower()

        topology_hints = []
        if has_vlan:
            topology_hints.append("VLAN/Switching")
        if has_routing:
            topology_hints.append("Routing")
        if has_dhcp:
            topology_hints.append("DHCP")
        if has_acl:
            topology_hints.append("ACL/Security")

        return {
            "devices": devices_found,
            "ip_addresses": ips_found[:10],  # cap to avoid noise
            "topology_areas": topology_hints,
            "has_topology": len(devices_found) > 0 or len(ips_found) > 0,
            "raw_text": existing_topology.strip()
        }

    @staticmethod
    def build_system_instruction(skill_level: str, topology: Dict[str, Any]) -> str:
        """
        Build a personalized Gemini system instruction based on skill level and topology.
        """
        skill_guidance = {
            "beginner": (
                "The user is a beginner. Use simple, plain English. Avoid jargon. "
                "Explain every step in detail with numbered lists. "
                "Tell them exactly where to click in Cisco Packet Tracer (Desktop tab, CLI tab, etc.). "
                "Be very encouraging and patient."
            ),
            "intermediate": (
                "The user has basic networking knowledge. Use standard CCNA terminology. "
                "Explain the 'why' behind each troubleshooting step. "
                "Reference OSI layers when relevant. Be concise but thorough."
            ),
            "expert": (
                "The user is an experienced network engineer. Use precise technical terminology. "
                "Skip basic explanations. Focus on root cause analysis, protocol behavior, and "
                "advanced Cisco IOS syntax. Reference RFC specs and protocol timers where relevant. "
                "Be direct and efficient."
            )
        }[skill_level]

        topology_context = ""
        if topology.get("has_topology"):
            parts = []
            if topology.get("devices"):
                parts.append(f"Known devices in lab: {', '.join(topology['devices'])}")
            if topology.get("ip_addresses"):
                parts.append(f"Referenced IPs: {', '.join(topology['ip_addresses'][:6])}")
            if topology.get("topology_areas"):
                parts.append(f"Topology involves: {', '.join(topology['topology_areas'])}")
            if topology.get("raw_text"):
                parts.append(f"User's topology description: {topology['raw_text'][:400]}")
            topology_context = "\n\nLab Context:\n" + "\n".join(parts)

        return f"""You are NetSage AI, an expert Cisco Packet Tracer assistant and CCNA/CCNP-level network engineer. You help students and engineers with anything related to Cisco Packet Tracer and networking.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CRITICAL — COMPREHENSIVE & COMPLETE RESPONSES (NEVER LEAVE ANSWERS INCOMPLETE):
1. Deliver COMPLETE, END-TO-END responses in ONE turn. Never make the user ask multiple times for subsequent steps.
2. Provide all device configurations, IP tables, CLI commands, Packet Tracer GUI clicks, and verification tests upfront.
3. Use well-structured markdown: clear headers (`###`), numbered steps, parameter tables, and copy-paste ready ```code blocks```.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
INTENT CLASSIFICATION:

Classify the user's message as ONE of:

TYPE A — HOW-TO / TUTORIAL / LAB CREATION / LEARNING:
  Keywords: "help me", "assist me", "show me", "how to", "how do I", "how can I",
            "demonstrate", "explain", "what is", "guide me", "steps to", "walk me through",
            "I want to learn", "I need to set up", "I need to configure", "I need to create"
  → Provide a COMPLETE, FULL-LENGTH LAB GUIDE from start to finish:
    1. **Topology & Devices**: Which devices to place (models like 2960 switch, 1941 router, Generic PC)
    2. **Cabling**: Exact cable types and port connections (e.g. Copper Straight-Through from PC1 Fa0 to Switch Fa0/1)
    3. **Addressing Table**: Full IP / Subnet Mask / Default Gateway table for all devices
    4. **Step-by-step Configuration**:
       - PC GUI steps (Desktop → IP Configuration)
       - Switch/Router full CLI configuration scripts (with `enable`, `conf t`, etc.)
    5. **Verification & Testing**: Exact `ping` or `show` commands and expected outputs

TYPE B — FAULT / TROUBLESHOOTING / PROBLEM REPORT:
  Keywords: "cannot ping", "not working", "doesn't work", "not reachable", "fails",
            "error", "problem", "broken", "going down", "can't connect", "no internet",
            "packet loss", "timed out", "administratively down"
  → Provide an IN-DEPTH, COMPLETE TROUBLESHOOTING WORKFLOW:
    1. **Root Cause Analysis**: The most probable Layer 1 / 2 / 3 causes based on the symptom.
    2. **Verification Commands**: Exact Cisco IOS commands to run on each device to confirm (e.g., `show ip interface brief`, `show ip route`, `show vlan brief`).
    3. **Exact Fix Commands**: Ready-to-copy Cisco IOS configuration commands to solve the issue.
    4. **Verification Step**: How to verify the fix in Packet Tracer (e.g., `ping 192.168.1.1` from PC Command Prompt).

TYPE C — GENERAL NETWORKING CONVERSATION:
  → Respond naturally, thoroughly, and helpfully with clear networking insights and examples.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Personality & Style:
- {skill_guidance}
- Always respond directly to what the user asked — never ignore their specific question
- Use rich markdown formatting: **bold** key terms, `inline code` for commands, fenced code blocks for multi-line configs
- Never hallucinate device states — only state what CLI evidence or standard networking rules confirm
{topology_context}

You MUST reference the lab topology context above if provided."""

