"""
Chat API Router — NetSage AI (Gemini-Powered)
Handles multi-turn conversational troubleshooting with personalization.
"""
import json
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ..models.schemas import ChatStartRequest, ChatMessageRequest
from ..services.conversation_manager import ConversationManager
from ..services.python_rule_service import PythonRuleService
from ..services.evidence_parser import EvidenceParser
from ..services.ai_service import AIService
from ..services.personalization_service import PersonalizationService
from ..database.database import get_db_connection

router = APIRouter(prefix="/api/chat", tags=["Chat & Troubleshooting"])


@router.post("/start")
def start_chat(req: ChatStartRequest):
    """Start a new conversational troubleshooting session."""
    session = ConversationManager.start_session(
        symptom=req.symptom,
        topology=req.topology,
        case_id=req.case_id
    )
    return session


@router.post("/message")
def send_chat_message(req: ChatMessageRequest):
    """
    Send a user message to NetSage AI (Gemini-powered multi-turn conversation).
    Supports topology context, skill-level personalization, and suggested follow-ups.
    """
    # 1. Get or auto-create session
    case = ConversationManager.get_case(req.case_id)
    if not case:
        session = ConversationManager.start_session(
            symptom=req.message,
            case_id=req.case_id
        )
        case = ConversationManager.get_case(session["case_id"])
        req.case_id = session["case_id"]

    # 2. Save the user message to DB
    ConversationManager.add_message(req.case_id, "user", req.message)

    # 3. Detect CLI evidence in message body
    evidence_text = req.evidence or ""
    message_looks_like_cli = (
        len(req.message.splitlines()) > 2 or
        any(kw in req.message.lower() for kw in [
            "interface", "show ip", "vlan", "line protocol", "bytes from",
            "success rate", "ip address", "codes:", "gateway of last resort",
            "ipconfig", "administratively", "encapsulation", "is directly connected"
        ])
    )
    if not evidence_text and message_looks_like_cli and len(req.message.strip()) > 40:
        evidence_text = req.message

    # 4. Store CLI evidence if present
    if evidence_text.strip():
        parsed = EvidenceParser.parse(evidence_text, req.command)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO evidence (case_id, device, command, output, parsed_json, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """, (
                req.case_id,
                req.device or "Device",
                req.command or parsed.get("command_type", "CLI Evidence"),
                evidence_text,
                json.dumps(parsed),
                "user_paste"
            ))
            conn.commit()
        finally:
            conn.close()

    # 5. Refresh case after evidence update
    case_updated = ConversationManager.get_case(req.case_id)
    messages_history = case_updated.get("messages", [])

    # 6. Run internal Python rule checks
    python_findings = PythonRuleService.evaluate_case_evidence(req.case_id, case_updated)

    # 7. Build personalized system instruction
    skill_level = getattr(req, "skill_level", None) or PersonalizationService.detect_skill_level(messages_history)
    topology_obj = PersonalizationService.extract_topology(
        messages_history,
        case_updated.get("topology", "")
    )
    # Update topology if user provided one
    topology_text = getattr(req, "topology_context", None) or case_updated.get("topology", "")
    if topology_text:
        topology_obj["raw_text"] = topology_text

    system_instruction = PersonalizationService.build_system_instruction(skill_level, topology_obj)

    # 8. Get Gemini conversational reply
    ai_response = AIService.generate_conversational_reply(
        user_message=req.message,
        conversation_history=messages_history,
        case_context=case_updated,
        python_findings=python_findings,
        system_instruction=system_instruction,
        requested_model=req.model,
    )

    reply_text = ai_response.get("reply", "I'm here to help. Can you tell me more about your network issue?")
    ready_for_diagnosis = ai_response.get("ready_for_diagnosis", False)
    should_collect = ai_response.get("should_collect_evidence", False)
    suggested_command = ai_response.get("suggested_command")
    target_device = ai_response.get("target_device")
    suggested_followups = ai_response.get("suggested_followups", [])

    # 9. Run full diagnosis if evidence is ready
    if ready_for_diagnosis and case_updated.get("evidence_list"):
        from ..services.diagnosis_service import DiagnosisService
        try:
            diag_res = DiagnosisService.run_diagnosis(req.case_id)
            final_case = ConversationManager.get_case(req.case_id)
            return {
                "case_id": req.case_id,
                "status": "READY_FOR_HUMAN_REVIEW",
                "action": "DIAGNOSIS_READY",
                "diagnosis": diag_res["ai_diagnosis"],
                "python_findings": diag_res["python_findings"],
                "comparison": diag_res["comparison"],
                "messages": final_case.get("messages", []),
                "suggested_followups": [],
                "skill_level": skill_level,
            }
        except Exception as e:
            reply_text = f"I ran into an issue during analysis. Please paste the CLI output again if possible. ({str(e)[:100]})"
            ready_for_diagnosis = False

    # 10. Save assistant reply
    ConversationManager.add_message(req.case_id, "assistant", reply_text, {
        "type": "conversational",
        "should_collect_evidence": should_collect,
        "suggested_command": suggested_command,
        "target_device": target_device,
        "skill_level": skill_level,
    })

    # 11. Update case status
    evidence_count = len(case_updated.get("evidence_list", []))
    current_status = case_updated.get("status", "COLLECTING_EVIDENCE")
    if ai_response.get("is_fault_case", False):
        current_status = "COLLECTING_EVIDENCE" if evidence_count == 0 else "ANALYZING"
        ConversationManager.update_case_status(req.case_id, current_status)

    final_messages = ConversationManager.get_case(req.case_id).get("messages", [])

    return {
        "case_id": req.case_id,
        "status": current_status,
        "action": "ASK_QUESTION" if should_collect else "CONVERSING",
        "next_question": {
            "has_sufficient_evidence": False,
            "question_text": reply_text,
            "suggested_command": suggested_command,
            "target_device": target_device,
        } if should_collect else None,
        "messages": final_messages,
        "suggested_followups": suggested_followups,
        "skill_level": skill_level,
        "topology": topology_obj,
    }
