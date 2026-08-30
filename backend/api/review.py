"""
Review API Router — NetSage AI
Handles human operator review (ACCEPT / EDIT / REJECT) (Section 13 & 19).
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from ..models.schemas import ReviewRequest
from ..services.review_service import ReviewService
from ..services.conversation_manager import ConversationManager
from ..database.database import get_db_connection

router = APIRouter(tags=["Human Review Gate"])


@router.post("/api/cases/{case_id}/review")
def review_diagnosis(case_id: str, req: ReviewRequest):
    """
    Accept, edit, or reject the AI recommendation.
    Mandatory human authority gate.
    """
    case = ConversationManager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

    result = ReviewService.submit_review(
        case_id=case_id,
        decision=req.decision,
        final_diagnosis=req.edited_diagnosis,
        correction_reason=req.reason,
        reviewer=req.reviewer or "Network Administrator"
    )
    return result


@router.get("/api/review")
@router.get("/api/cases/{case_id}/review")
def get_reviews(case_id: Optional[str] = None, decision: Optional[str] = Query(None)):
    """List human review records."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM human_reviews WHERE 1=1"
        params = []
        if case_id:
            query += " AND case_id = ?"
            params.append(case_id)
        if decision and decision != "All":
            query += " AND decision = ?"
            params.append(decision.upper())
        query += " ORDER BY timestamp DESC"
        cursor.execute(query, params)
        reviews = [dict(r) for r in cursor.fetchall()]
        return {"reviews": reviews, "total": len(reviews)}
    finally:
        conn.close()
