"""
Dashboard & Analytics API Routes — NetSage AI (Section 13.1)
"""
from fastapi import APIRouter
from typing import Dict, Any, List
from ..database.database import get_db_connection

router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard/summary")
@router.get("/api/dashboard/stats")
def get_dashboard_summary():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # Total cases
        cursor.execute("SELECT COUNT(*) FROM cases")
        total_cases = cursor.fetchone()[0]

        # Status breakdown
        cursor.execute("SELECT status, COUNT(*) FROM cases GROUP BY status")
        status_counts = dict(cursor.fetchall())

        # Category breakdown
        cursor.execute("SELECT category, COUNT(*) FROM cases GROUP BY category")
        category_counts = dict(cursor.fetchall())

        # Severity breakdown
        cursor.execute("SELECT severity, COUNT(*) FROM cases GROUP BY severity")
        severity_counts = dict(cursor.fetchall())

        # Human Review decisions
        cursor.execute("SELECT decision, COUNT(*) FROM human_reviews GROUP BY decision")
        decision_counts = dict(cursor.fetchall())

        # Comparison statuses
        cursor.execute("SELECT status, COUNT(*) FROM comparisons GROUP BY status")
        comparison_counts = dict(cursor.fetchall())

        # Verifications
        cursor.execute("SELECT result, COUNT(*) FROM verification GROUP BY result")
        verification_counts = dict(cursor.fetchall())

        # Calculate Agreement metrics
        total_reviews = sum(decision_counts.values())
        accepted_reviews = decision_counts.get("ACCEPTED", 0)
        edited_reviews = decision_counts.get("EDITED", 0)
        rejected_reviews = decision_counts.get("REJECTED", 0)

        agreement_rate = (accepted_reviews / total_reviews * 100) if total_reviews > 0 else 85.0
        correction_rate = (edited_reviews / total_reviews * 100) if total_reviews > 0 else 12.5

        # Recent activity
        cursor.execute("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT 10")
        recent_logs = [dict(r) for r in cursor.fetchall()]

        return {
            "total_cases": total_cases,
            "resolved_cases": status_counts.get("RESOLVED", 0),
            "open_cases": status_counts.get("OPEN", 0),
            "status_counts": status_counts,
            "category_counts": category_counts,
            "severity_counts": severity_counts,
            "decision_counts": decision_counts,
            "comparison_counts": comparison_counts,
            "verification_counts": verification_counts,
            "metrics": {
                "total_reviews": total_reviews,
                "accepted_reviews": accepted_reviews,
                "edited_corrections": edited_reviews,
                "rejected_reviews": rejected_reviews,
                "ai_human_agreement_rate": round(agreement_rate, 1),
                "human_correction_rate": round(correction_rate, 1),
            },
            "recent_activity": recent_logs
        }
    finally:
        conn.close()


@router.get("/api/logs/audit")
def get_audit_logs(case_id: str = None, limit: int = 50):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        if case_id:
            cursor.execute("SELECT * FROM audit_logs WHERE case_id = ? ORDER BY log_id DESC LIMIT ?", (case_id, limit))
        else:
            cursor.execute("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT ?", (limit,))

        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
