"""
Verification API Routes — NetSage AI (Section 13.1)
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from ..database.database import get_db_connection
from ..models.review import VerificationRequest
from ..services.verification_service import evaluate_verification

router = APIRouter(prefix="/api/cases", tags=["verification"])


@router.post("/{case_id}/verify")
def verify_fix_endpoint(case_id: str, ver_req: VerificationRequest):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    finally:
        conn.close()

    result = evaluate_verification(
        case_id=case_id,
        tests=ver_req.tests,
        test_output=ver_req.test_output,
        notes=ver_req.notes
    )
    return result
