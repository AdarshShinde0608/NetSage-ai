"""
Review Repository — NetSage AI
All SQL for human_reviews, verification, and audit_logs tables.
"""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..database import get_db_connection


class ReviewRepository:
    """Data access object for review/audit tables."""

    # ── Human Reviews ─────────────────────────────────────────────────────────

    def save_review(
        self,
        case_id: str,
        decision: str,
        final_diagnosis: str,
        original_diagnosis: Optional[str] = None,
        correction_reason: Optional[str] = None,
        reviewer: str = "Network Administrator",
    ) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute(
                """
                INSERT INTO human_reviews
                    (case_id, decision, original_diagnosis, final_diagnosis,
                     correction_reason, reviewer, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (case_id, decision, original_diagnosis, final_diagnosis, correction_reason, reviewer, now),
            )
            review_id = cursor.lastrowid
            conn.commit()
            return {
                "review_id": review_id,
                "case_id": case_id,
                "decision": decision,
                "original_diagnosis": original_diagnosis,
                "final_diagnosis": final_diagnosis,
                "correction_reason": correction_reason,
                "reviewer": reviewer,
                "timestamp": now,
            }
        finally:
            conn.close()

    def get_latest_review(self, case_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM human_reviews WHERE case_id = ? ORDER BY review_id DESC LIMIT 1",
                (case_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_reviews(self, decision: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT r.*, c.category, c.symptom, c.severity, c.expected_fault
                FROM human_reviews r
                JOIN cases c ON r.case_id = c.case_id
            """
            params: List[Any] = []
            if decision and decision.lower() != "all":
                query += " WHERE LOWER(r.decision) = LOWER(?)"
                params.append(decision)
            query += " ORDER BY r.review_id DESC"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # ── Verification ──────────────────────────────────────────────────────────

    def save_verification(
        self,
        case_id: str,
        tests: Dict[str, Any],
        result: str,
        status: str,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute(
                """
                INSERT INTO verification (case_id, tests, result, status, notes, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (case_id, json.dumps(tests), result, status, notes, now),
            )
            conn.commit()
            return {
                "verification_id": cursor.lastrowid,
                "case_id": case_id,
                "tests": tests,
                "result": result,
                "status": status,
                "notes": notes,
                "timestamp": now,
            }
        finally:
            conn.close()

    # ── Audit Logs ────────────────────────────────────────────────────────────

    def add_audit_log(
        self,
        case_id: str,
        event_type: str,
        actor: str,
        details: str,
    ) -> None:
        conn = get_db_connection()
        try:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
                """,
                (case_id, event_type, actor, details, now),
            )
            conn.commit()
        finally:
            conn.close()

    def list_audit_logs(
        self, case_id: Optional[str] = None, limit: int = 50
    ) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            if case_id:
                cursor.execute(
                    "SELECT * FROM audit_logs WHERE case_id = ? ORDER BY log_id DESC LIMIT ?",
                    (case_id, limit),
                )
            else:
                cursor.execute(
                    "SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT ?",
                    (limit,),
                )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()
