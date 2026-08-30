"""
Diagnosis API Routes — NetSage AI (Section 13.1)
"""
import os
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional

from ..database.database import get_db_connection
from ..engine.rule_engine import run_rule_engine
from ..engine.ai_engine import diagnose_case
from ..engine.comparison import compare_findings

LOGS_AI_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "logs", "ai_responses"))
LOGS_PY_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "logs", "python_findings"))
os.makedirs(LOGS_AI_DIR, exist_ok=True)
os.makedirs(LOGS_PY_DIR, exist_ok=True)

router = APIRouter(prefix="/api/cases", tags=["diagnosis"])


@router.post("/{case_id}/rules")
def run_rules_endpoint(case_id: str):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        case_row = cursor.fetchone()
        if not case_row:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        case_dict = dict(case_row)
        now = datetime.now(timezone.utc).isoformat()

        # Run deterministic rules
        rule_results = run_rule_engine(case_dict)
        findings = rule_results.get("findings", [])

        # Delete old findings for this case and insert new ones
        cursor.execute("DELETE FROM python_findings WHERE case_id = ?", (case_id,))
        for f in findings:
            rule_id = f.get("rule_id") or f.get("rule", "RULE")
            cursor.execute("""
            INSERT INTO python_findings (case_id, rule_id, category, status, severity, confidence, evidence, recommendation, raw_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                case_id,
                rule_id,
                f.get("category", case_dict.get("category", "General")),
                f.get("status", "INFO"),
                f.get("severity", "MEDIUM"),
                float(f.get("confidence", 1.0)),
                json.dumps(f.get("evidence", [f.get("finding", "")])),
                f.get("recommendation", ""),
                json.dumps(f),
                now
            ))

        # Audit log
        cursor.execute("""
        INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
        """, (case_id, "PYTHON_RULES_EXECUTED", "Python Engine", f"Executed {len(findings)} checks. Status: {rule_results.get('summary', {}).get('overall_status')}", now))

        conn.commit()

        # Log to file
        with open(os.path.join(LOGS_PY_DIR, f"{case_id}_python.json"), "w", encoding="utf-8") as lf:
            json.dump(rule_results, lf, indent=2)

        return rule_results
    finally:
        conn.close()


@router.post("/{case_id}/diagnose")
def run_diagnose_endpoint(case_id: str):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        case_row = cursor.fetchone()
        if not case_row:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        case_dict = dict(case_row)
        now = datetime.now(timezone.utc).isoformat()

        # 1. Run Python rules first if not already run
        cursor.execute("SELECT * FROM python_findings WHERE case_id = ?", (case_id,))
        existing_findings = cursor.fetchall()
        if not existing_findings:
            rule_results = run_rule_engine(case_dict)
            findings = rule_results.get("findings", [])
            for f in findings:
                rule_id = f.get("rule_id") or f.get("rule", "RULE")
                cursor.execute("""
                INSERT INTO python_findings (case_id, rule_id, category, status, severity, confidence, evidence, recommendation, raw_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    case_id,
                    rule_id,
                    f.get("category", case_dict.get("category", "General")),
                    f.get("status", "INFO"),
                    f.get("severity", "MEDIUM"),
                    float(f.get("confidence", 1.0)),
                    json.dumps(f.get("evidence", [f.get("finding", "")])),
                    f.get("recommendation", ""),
                    json.dumps(f),
                    now
                ))
            python_findings = findings
        else:
            python_findings = [dict(r) for r in existing_findings]

        # 2. Run AI diagnosis
        ai_diag = diagnose_case(
            case_id=case_id,
            device=case_dict.get("device") or "R1",
            symptom=case_dict.get("symptom") or "",
            topology=case_dict.get("topology") or "",
            show_output=case_dict.get("show_output") or "",
            python_findings=python_findings,
            category=case_dict.get("category") or "General",
            severity=case_dict.get("severity") or "High",
        )

        # Insert AI diagnosis
        cursor.execute("""
        INSERT INTO ai_diagnoses (case_id, root_cause, confidence, osi_layer, severity, evidence, next_command, fix_steps, reasoning_summary, raw_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_id,
            ai_diag.get("root_cause", ""),
            float(ai_diag.get("confidence", 0.8)),
            ai_diag.get("osi_layer", "Layer 3"),
            ai_diag.get("severity", "High"),
            json.dumps(ai_diag.get("evidence", [])),
            ai_diag.get("next_command", "show running-config"),
            json.dumps(ai_diag.get("fix_steps", [])),
            ai_diag.get("reasoning_summary", ""),
            json.dumps(ai_diag),
            now
        ))
        diag_id = cursor.lastrowid

        # 3. Run Comparison Engine
        comp_result = compare_findings(ai_diag, python_findings, case_dict.get("show_output", ""))
        cursor.execute("""
        INSERT INTO comparisons (case_id, status, ai_root_cause, python_primary_rule, confidence_match, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            case_id,
            comp_result["status"],
            comp_result["ai_root_cause"],
            comp_result.get("python_primary_rule"),
            float(comp_result.get("confidence_match", 1.0)),
            comp_result["details"],
            now
        ))

        # Audit log
        cursor.execute("""
        INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
        """, (case_id, "AI_DIAGNOSIS_COMPLETED", "Gemini AI", f"Diagnosed: '{ai_diag.get('root_cause')}'. Comparison: {comp_result['status']}", now))

        conn.commit()

        # Log to file
        with open(os.path.join(LOGS_AI_DIR, f"{case_id}_ai.json"), "w", encoding="utf-8") as lf:
            json.dump(ai_diag, lf, indent=2)

        return {
            "diagnosis_id": diag_id,
            "case_id": case_id,
            "ai_diagnosis": ai_diag,
            "python_findings": python_findings,
            "comparison": comp_result
        }
    finally:
        conn.close()


@router.get("/{case_id}/comparison")
def get_comparison_endpoint(case_id: str):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM comparisons WHERE case_id = ? ORDER BY comparison_id DESC LIMIT 1", (case_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"No comparison found for case {case_id}")
        return dict(row)
    finally:
        conn.close()
