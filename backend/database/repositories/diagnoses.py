"""
Diagnosis Repository — NetSage AI
All SQL for python_findings, ai_diagnoses, and comparisons tables.
"""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..database import get_db_connection


class DiagnosisRepository:
    """Data access object for diagnosis-related tables."""

    # ── Python Findings ──────────────────────────────────────────────────────

    def get_python_findings(self, case_id: str) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM python_findings WHERE case_id = ? ORDER BY finding_id DESC",
                (case_id,),
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def save_python_findings(self, case_id: str, findings: List[Dict[str, Any]]) -> None:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute("DELETE FROM python_findings WHERE case_id = ?", (case_id,))
            for f in findings:
                rule_id = f.get("rule_id") or f.get("rule", "RULE")
                cursor.execute(
                    """
                    INSERT INTO python_findings
                        (case_id, rule_id, category, status, severity, confidence,
                         evidence, recommendation, raw_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        case_id,
                        rule_id,
                        f.get("category", "General"),
                        f.get("status", "INFO"),
                        f.get("severity", "MEDIUM"),
                        float(f.get("confidence", 1.0)),
                        json.dumps(f.get("evidence", [f.get("finding", "")])),
                        f.get("recommendation", ""),
                        json.dumps(f),
                        now,
                    ),
                )
            conn.commit()
        finally:
            conn.close()

    # ── AI Diagnoses ─────────────────────────────────────────────────────────

    def save_ai_diagnosis(self, case_id: str, diag: Dict[str, Any]) -> int:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute(
                """
                INSERT INTO ai_diagnoses
                    (case_id, root_cause, confidence, osi_layer, severity, evidence,
                     next_command, fix_steps, reasoning_summary, raw_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    diag.get("root_cause", ""),
                    float(diag.get("confidence", 0.8)),
                    diag.get("osi_layer", "Layer 3"),
                    diag.get("severity", "High"),
                    json.dumps(diag.get("evidence", [])),
                    diag.get("next_command", "show running-config"),
                    json.dumps(diag.get("fix_steps", [])),
                    diag.get("reasoning_summary", ""),
                    json.dumps(diag),
                    now,
                ),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    # ── Comparisons ──────────────────────────────────────────────────────────

    def save_comparison(self, case_id: str, comp: Dict[str, Any]) -> None:
        conn = get_db_connection()
        try:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO comparisons
                    (case_id, status, ai_root_cause, python_primary_rule, confidence_match,
                     details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    comp["status"],
                    comp["ai_root_cause"],
                    comp.get("python_primary_rule"),
                    float(comp.get("confidence_match", 1.0)),
                    comp["details"],
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def get_latest_comparison(self, case_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM comparisons WHERE case_id = ? ORDER BY comparison_id DESC LIMIT 1",
                (case_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
