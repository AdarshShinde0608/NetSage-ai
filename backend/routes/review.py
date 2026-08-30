"""
Human Review API Routes — NetSage AI (Section 13.1 & 15)
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional

from ..database.database import get_db_connection
from ..models.review import HumanReviewRequest, HumanReviewResponse
from ..services.review_service import submit_human_review

router = APIRouter(tags=["review"])


@router.post("/api/cases/{case_id}/review")
def save_review_endpoint(case_id: str, review_req: HumanReviewRequest):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    finally:
        conn.close()

    result = submit_human_review(
        case_id=case_id,
        decision=review_req.decision,
        final_diagnosis=review_req.final_diagnosis,
        original_diagnosis=review_req.original_diagnosis,
        correction_reason=review_req.correction_reason,
        reviewer=review_req.reviewer or "Network Administrator"
    )
    return result


@router.get("/api/cases/{case_id}/review")
def get_case_review(case_id: str):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM human_reviews WHERE case_id = ? ORDER BY review_id DESC LIMIT 1", (case_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"No review found for case {case_id}")
        return dict(row)
    finally:
        conn.close()


@router.get("/api/review")
def list_all_reviews(decision: Optional[str] = None):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        query = """
        SELECT r.*, c.category, c.symptom, c.severity, c.expected_fault
        FROM human_reviews r
        JOIN cases c ON r.case_id = c.case_id
        """
        params = []
        if decision and decision.lower() != "all":
            query += " WHERE LOWER(r.decision) = LOWER(?)"
            params.append(decision)

        query += " ORDER BY r.review_id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [dict(r) for r in rows]
    finally:
        conn.close()
