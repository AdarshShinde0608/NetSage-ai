"""
Conversational Assistant Route — NetSage AI (Section 21)
"""
import requests
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from ..core.config import get_settings

router = APIRouter(tags=["chat"])


class ChatMessage(BaseModel):
    role: str  # user, assistant, system
    content: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = []
    case_context: Optional[Dict[str, Any]] = None


@router.post("/api/chat")
def chat_assistant(req: ChatRequest):
    settings = get_settings()
    api_key = settings.gemini_api_key
    model_name = settings.gemini_model

    context_str = ""
    if req.case_context:
        context_str = (
            f"\nCurrent Working Case: {req.case_context.get('case_id')}\n"
            f"Device: {req.case_context.get('device')}\n"
            f"Symptom: {req.case_context.get('symptom')}\n"
            f"Evidence: {req.case_context.get('show_output', '')[:300]}...\n"
        )

    system_instruction = (
        "You are NetSage AI Assistant, a specialized Cisco Packet Tracer and CCNA troubleshooting advisor. "
        "Provide expert, concise, step-by-step guidance referencing Cisco show and configuration commands. "
        f"{context_str}"
    )

    if settings.is_gemini_configured():
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            contents = []
            for h in req.history:
                role = "user" if h.role == "user" else "model"
                contents.append({"role": role, "parts": [{"text": h.content}]})
            contents.append({"role": "user", "parts": [{"text": req.message}]})

            payload = {
                "contents": contents,
                "systemInstruction": {"parts": [{"text": system_instruction}]},
                "generationConfig": {"temperature": 0.3}
            }
            res = requests.post(url, json=payload, timeout=12)
            if res.status_code == 200:
                data = res.json()
                reply = data["candidates"][0]["content"]["parts"][0]["text"]
                return {"reply": reply}
        except Exception as e:
            print(f"[Chat Assistant] API fallback: {e}")

    # Heuristic smart response
    msg_low = req.message.lower()
    if "route" in msg_low or "routing" in msg_low:
        reply = (
            "To troubleshoot routing issues in Cisco Packet Tracer:\n"
            "1. Run `show ip route` to check if destination subnet is in the routing table.\n"
            "2. Verify next-hop reachability with `ping <next-hop-ip>`.\n"
            "3. If missing, configure a static route: `ip route <dest-net> <mask> <next-hop-ip>`."
        )
    elif "vlan" in msg_low or "trunk" in msg_low:
        reply = (
            "To troubleshoot VLAN/Trunking problems:\n"
            "1. Run `show vlan brief` to ensure the VLAN ID exists and is active.\n"
            "2. Run `show interfaces trunk` to verify the interconnecting link is trunking (802.1Q) and native VLANs match on both ends.\n"
            "3. Check access port assignment with `show interfaces <port> switchport`."
        )
    elif "dhcp" in msg_low:
        reply = (
            "To troubleshoot DHCP allocation issues:\n"
            "1. Run `show ip dhcp pool` to verify the network scope and default-router.\n"
            "2. Inspect `show ip dhcp excluded-address` to ensure usable pool addresses remain.\n"
            "3. If crossing routers, verify `ip helper-address <server-ip>` on the client's gateway interface."
        )
    else:
        reply = (
            f"NetSage AI Assistant is ready. To analyze a fault, submit your symptom, topology, and Cisco `show` command evidence. "
            "You can execute deterministic Python checks and AI diagnosis in parallel, then perform mandatory human review."
        )

    return {"reply": reply}
