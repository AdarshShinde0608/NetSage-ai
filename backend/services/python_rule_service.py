"""
Python Rule Service — NetSage AI
Internal deterministic validator service used by the assistant (Section 8).
The user does not need to separately open a Python checker; NetSage executes these rules automatically.
"""
import os
import sys
import json
from typing import Dict, Any, List
from ..database.database import get_db_connection

# Ensure rules module is accessible
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from rules.rule_engine import run_rule_engine


class PythonRuleService:

    @classmethod
    def evaluate_case_evidence(cls, case_id: str, case_context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Runs the deterministic Python rule engine against all accumulated evidence for a case.
        Saves findings to the database and returns the findings list.
        """
        # Aggregate all show outputs collected in this case
        evidence_list = case_context.get("evidence_list", [])
        combined_output = "\n".join([
            e.get("output", "") if isinstance(e, dict) else str(e)
            for e in evidence_list
        ])
        if not combined_output:
            combined_output = case_context.get("show_output", "")

        engine_input = {
            "case_id": case_id,
            "category": case_context.get("category", "General"),
            "show_output": combined_output,
            "symptom": case_context.get("symptom", ""),
            "topology": case_context.get("topology", "")
        }

        # Run deterministic engine
        engine_report = run_rule_engine(engine_input)
        findings = engine_report.get("findings", [])

        # Persist findings to database
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM python_findings WHERE case_id = ?", (case_id,))
            for f in findings:
                ev_raw = f.get("evidence", f.get("description", ""))
                ev_str = json.dumps(ev_raw) if isinstance(ev_raw, (list, dict)) else str(ev_raw)

                rec_raw = f.get("recommendation", f.get("suggested_fix", ""))
                rec_str = json.dumps(rec_raw) if isinstance(rec_raw, (list, dict)) else str(rec_raw)

                cursor.execute("""
                INSERT INTO python_findings (
                    case_id, rule_id, category, status, severity,
                    confidence, evidence, recommendation, raw_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """, (
                    case_id,
                    f.get("rule_id", "RULE_CHECK"),
                    f.get("category", case_context.get("category", "General")),
                    f.get("status", "FAIL"),
                    f.get("severity", "High"),
                    float(f.get("confidence", 1.0)),
                    ev_str,
                    rec_str,
                    json.dumps(f)
                ))
            conn.commit()
        finally:
            conn.close()

        return findings
