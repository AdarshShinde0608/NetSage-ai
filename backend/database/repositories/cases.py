"""
Case Repository — NetSage AI
All SQL for the cases table lives here.
"""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..database import get_db_connection


class CaseRepository:
    """Data access object for the cases table."""

    def get_by_id(self, case_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_all(
        self,
        category: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM cases WHERE 1=1"
            params: List[Any] = []

            if category and category.lower() != "all":
                query += " AND LOWER(category) = LOWER(?)"
                params.append(category)
            if status and status.lower() != "all":
                query += " AND LOWER(status) = LOWER(?)"
                params.append(status)
            if search:
                query += " AND (case_id LIKE ? OR symptom LIKE ? OR expected_fault LIKE ? OR category LIKE ?)"
                term = f"%{search}%"
                params.extend([term, term, term, term])

            count_query = query.replace("SELECT *", "SELECT COUNT(*)")
            cursor.execute(count_query, params)
            total = cursor.fetchone()[0]

            query += " ORDER BY case_id ASC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            cursor.execute(query, params)
            cases = [dict(r) for r in cursor.fetchall()]
            return {"total": total, "cases": cases}
        finally:
            conn.close()

    def update_status(self, case_id: str, status: str) -> None:
        conn = get_db_connection()
        try:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ?",
                (status, now, case_id),
            )
            conn.commit()
        finally:
            conn.close()
