"""
Evidence API Routes — NetSage AI (Section 13.1)
"""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from pydantic import BaseModel

from ..database.database import get_db_connection
from ..models.evidence import EvidenceInput
from ..services.evidence_service import normalize_evidence

router = APIRouter(tags=["evidence"])


class NormalizeRequest(BaseModel):
    device: Optional[str] = "R1"
    command: Optional[str] = "show running-config"
    output: str


@router.post("/api/cases/{case_id}/evidence")
def submit_case_evidence(case_id: str, ev_in: EvidenceInput):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        normalized = normalize_evidence(ev_in.device or "R1", ev_in.command or "", ev_in.output)
        now = datetime.now(timezone.utc).isoformat()

        cursor.execute("""
        INSERT INTO evidence (case_id, device, command, output, parsed_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            case_id,
            ev_in.device or "R1",
            ev_in.command or normalized["command_type"],
            ev_in.output,
            json.dumps(normalized["parsed"]),
            now
        ))
        ev_id = cursor.lastrowid

        cursor.execute("""
        UPDATE cases SET show_output = ?, show_command = ?, device = ?, updated_at = ?
        WHERE case_id = ?
        """, (ev_in.output, ev_in.command or normalized["command_type"], ev_in.device or "R1", now, case_id))

        cursor.execute("""
        INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
        """, (case_id, "EVIDENCE_SUBMITTED", "User", f"Submitted {normalized['command_type']} evidence ({len(ev_in.output)} chars)", now))

        conn.commit()

        return {
            "evidence_id": ev_id,
            "case_id": case_id,
            "normalized": normalized
        }
    finally:
        conn.close()


@router.post("/api/evidence/normalize")
def normalize_evidence_endpoint(req: NormalizeRequest):
    return normalize_evidence(req.device or "R1", req.command or "", req.output)
