"""
Cases API Route — NetSage AI (Section 13.1)
"""
import os
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List, Dict, Any

from ..database.database import get_db_connection, seed_cases_from_csv
from ..models.case import CaseCreate, CaseResponse, CaseUpdate

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("", response_model=Dict[str, Any])
def list_cases(
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        query = "SELECT * FROM cases WHERE 1=1"
        params = []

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

        query += " ORDER BY case_id ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()
        cases = [dict(r) for r in rows]

        # Total count
        count_query = "SELECT COUNT(*) FROM cases WHERE 1=1"
        count_params = []
        if category and category.lower() != "all":
            count_query += " AND LOWER(category) = LOWER(?)"
            count_params.append(category)
        if status and status.lower() != "all":
            count_query += " AND LOWER(status) = LOWER(?)"
            count_params.append(status)
        if search:
            count_query += " AND (case_id LIKE ? OR symptom LIKE ? OR expected_fault LIKE ? OR category LIKE ?)"
            term = f"%{search}%"
            count_params.extend([term, term, term, term])

        cursor.execute(count_query, count_params)
        total = cursor.fetchone()[0]

        return {"total": total, "cases": cases}
    finally:
        conn.close()


@router.get("/{case_id}", response_model=Dict[str, Any])
def get_case(case_id: str):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        case_row = cursor.fetchone()
        if not case_row:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        case_data = dict(case_row)

        # Fetch attached evidence
        cursor.execute("SELECT * FROM evidence WHERE case_id = ? ORDER BY evidence_id ASC", (case_id,))
        case_data["evidence"] = [dict(r) for r in cursor.fetchall()]

        # Fetch python findings
        cursor.execute("SELECT * FROM python_findings WHERE case_id = ? ORDER BY finding_id DESC", (case_id,))
        findings = []
        for r in cursor.fetchall():
            d = dict(r)
            if d.get("raw_json"):
                try:
                    d["details"] = json.loads(d["raw_json"])
                except Exception:
                    pass
            findings.append(d)
        case_data["python_findings"] = findings

        # Fetch AI diagnosis
        cursor.execute("SELECT * FROM ai_diagnoses WHERE case_id = ? ORDER BY diagnosis_id DESC LIMIT 1", (case_id,))
        ai_row = cursor.fetchone()
        if ai_row:
            ai_data = dict(ai_row)
            if ai_data.get("evidence"):
                try:
                    ai_data["evidence"] = json.loads(ai_data["evidence"])
                except Exception:
                    pass
            if ai_data.get("fix_steps"):
                try:
                    ai_data["fix_steps"] = json.loads(ai_data["fix_steps"])
                except Exception:
                    pass
            case_data["ai_diagnosis"] = ai_data
        else:
            case_data["ai_diagnosis"] = None

        # Fetch comparison
        cursor.execute("SELECT * FROM comparisons WHERE case_id = ? ORDER BY comparison_id DESC LIMIT 1", (case_id,))
        comp_row = cursor.fetchone()
        case_data["comparison"] = dict(comp_row) if comp_row else None

        # Fetch review
        cursor.execute("SELECT * FROM human_reviews WHERE case_id = ? ORDER BY review_id DESC LIMIT 1", (case_id,))
        rev_row = cursor.fetchone()
        case_data["review"] = dict(rev_row) if rev_row else None

        # Fetch verification
        cursor.execute("SELECT * FROM verification WHERE case_id = ? ORDER BY verification_id DESC LIMIT 1", (case_id,))
        ver_row = cursor.fetchone()
        if ver_row:
            ver_data = dict(ver_row)
            if ver_data.get("tests"):
                try:
                    ver_data["tests"] = json.loads(ver_data["tests"])
                except Exception:
                    pass
            case_data["verification"] = ver_data
        else:
            case_data["verification"] = None

        # Fetch audit logs
        cursor.execute("SELECT * FROM audit_logs WHERE case_id = ? ORDER BY log_id DESC", (case_id,))
        case_data["audit_logs"] = [dict(r) for r in cursor.fetchall()]

        return case_data
    finally:
        conn.close()


@router.post("", response_model=Dict[str, Any])
def create_case(case_in: CaseCreate):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("""
        INSERT OR REPLACE INTO cases (
            case_id, category, symptom, topology, device,
            show_command, show_output, expected_fault, osi_layer,
            concept, severity, expected_fix, verification_command,
            status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_in.case_id,
            case_in.category,
            case_in.symptom,
            case_in.topology,
            case_in.device or "R1",
            case_in.show_command or "show running-config",
            case_in.show_output or "",
            case_in.expected_fault or "",
            case_in.osi_layer or "Layer 3",
            case_in.concept or case_in.category,
            case_in.severity or "Medium",
            case_in.expected_fix or "",
            case_in.verification_command or "ping",
            "OPEN",
            now,
            now,
        ))

        # Also log to audit logs
        cursor.execute("""
        INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
        """, (case_in.case_id, "CASE_CREATED", "User", f"Created troubleshooting case {case_in.case_id}", now))

        conn.commit()
        return {"message": "Case created successfully", "case_id": case_in.case_id}
    finally:
        conn.close()
