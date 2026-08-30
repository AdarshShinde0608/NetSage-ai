"""
Evidence API Router — NetSage AI
Receives and stores raw or parsed CLI output and triggers normalization (Section 13).
"""
from fastapi import APIRouter, HTTPException
import json
from ..models.schemas import EvidenceRequest
from ..services.evidence_parser import EvidenceParser
from ..services.conversation_manager import ConversationManager
from ..services.python_rule_service import PythonRuleService
from ..database.database import get_db_connection

router = APIRouter(prefix="/api/evidence", tags=["Evidence Ingestion"])


@router.post("")
def add_evidence(req: EvidenceRequest):
    """Store pasted or uploaded CLI evidence for a case."""
    case = ConversationManager.get_case(req.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {req.case_id} not found")

    parsed = EvidenceParser.parse(req.raw_output, req.command)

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
            req.raw_output,
            json.dumps(parsed),
            req.source or "user_paste"
        ))
        evidence_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    # Re-evaluate deterministic Python rules in background
    updated_case = ConversationManager.get_case(req.case_id)
    findings = PythonRuleService.evaluate_case_evidence(req.case_id, updated_case)

    return {
        "status": "success",
        "evidence_id": evidence_id,
        "case_id": req.case_id,
        "command_type": parsed.get("command_type"),
        "parsed": parsed.get("parsed"),
        "python_findings_count": len(findings)
    }


@router.post("/normalize")
def normalize_evidence_preview(payload: dict):
    """Utility endpoint to test normalization of arbitrary CLI text."""
    raw = payload.get("output") or payload.get("raw_output") or ""
    cmd = payload.get("command")
    return EvidenceParser.parse(raw, cmd)
