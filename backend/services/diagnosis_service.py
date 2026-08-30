"""
Diagnosis Service — NetSage AI
Combines AI interpretation and deterministic Python findings into a consensus finding report.
Transitions case state to READY_FOR_REVIEW.
"""
import json
from typing import Dict, Any
from ..database.database import get_db_connection
from .conversation_manager import ConversationManager
from .python_rule_service import PythonRuleService
from .ai_service import AIService


class DiagnosisService:

    @classmethod
    def run_diagnosis(cls, case_id: str) -> Dict[str, Any]:
        """
        1. Retrieves case and evidence.
        2. Executes deterministic Python rules.
        3. Invokes AI diagnosis.
        4. Compares findings (AGREEMENT / PARTIAL / CONFLICT / INSUFFICIENT).
        5. Persists diagnosis and comparison.
        6. Updates case state to READY_FOR_REVIEW.
        """
        case_data = ConversationManager.get_case(case_id)
        if not case_data:
            raise ValueError(f"Case {case_id} not found")

        # 1. Execute deterministic Python rules internally
        python_findings = PythonRuleService.evaluate_case_evidence(case_id, case_data)

        # 2. Invoke NetSage AI engine
        ai_diag = AIService.generate_diagnosis(case_data, python_findings)

        # Ensure root_cause is string
        rc = ai_diag.get("root_cause", "")
        if isinstance(rc, list):
            ai_diag["root_cause"] = " | ".join(str(x) for x in rc)
        elif isinstance(rc, dict):
            ai_diag["root_cause"] = json.dumps(rc)
        else:
            ai_diag["root_cause"] = str(rc)

        # 3. Finding Comparison Consensus
        comparison = cls.compare_findings(ai_diag, python_findings)

        # 4. Persist AI Diagnosis
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO ai_diagnoses (
                case_id, root_cause, confidence, osi_layer, severity,
                evidence, next_command, fix_steps, reasoning_summary, raw_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """, (
                case_id,
                ai_diag.get("root_cause", ""),
                float(ai_diag.get("confidence", 0.90)),
                ai_diag.get("osi_layer", "Layer 3"),
                ai_diag.get("severity", "High"),
                json.dumps(ai_diag.get("evidence", [])),
                ai_diag.get("next_command", ""),
                json.dumps(ai_diag.get("fix_steps", [])),
                f"Consensus: {comparison['status']}",
                json.dumps(ai_diag)
            ))

            # Persist comparison
            cursor.execute("""
            INSERT INTO comparisons (
                case_id, status, ai_root_cause, python_primary_rule,
                confidence_match, details, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """, (
                case_id,
                comparison["status"],
                ai_diag.get("root_cause", ""),
                python_findings[0].get("rule_id", "NONE") if python_findings else "NONE",
                float(ai_diag.get("confidence", 0.90)),
                json.dumps(comparison)
            ))

            # Audit log
            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'DIAGNOSIS_COMPLETED', 'AI', ?, datetime('now'))
            """, (case_id, json.dumps({
                "root_cause": ai_diag.get("root_cause"),
                "comparison": comparison["status"]
            })))

            conn.commit()
        finally:
            conn.close()

        # 5. Transition state
        ConversationManager.update_case_status(case_id, "READY_FOR_HUMAN_REVIEW", "Diagnosis generated; awaiting human review gate")

        # 6. Add assistant message summarizing diagnosis for conversational UI
        summary_msg = (
            f"### 🔍 NetSage Diagnostic Recommendation\n\n"
            f"**Root Cause:** {ai_diag.get('root_cause')}\n\n"
            f"**Confidence:** {int(float(ai_diag.get('confidence', 0.9)) * 100)}% ({ai_diag.get('severity', 'High')} Severity / {ai_diag.get('osi_layer', 'Layer 3')})\n\n"
            f"**Evidence Grounding:**\n" + "\n".join([f"- {ev}" for ev in ai_diag.get('evidence', [])]) + "\n\n"
            f"**Deterministic Validator (Python):** {', '.join([f.get('rule_id', 'CHECK') for f in python_findings]) if python_findings else 'Passed baseline rules'}\n\n"
            f"⚠️ **Human Review Required**: Please review this recommendation below and click **ACCEPT**, **EDIT**, or **REJECT**."
        )
        ConversationManager.add_message(case_id, "assistant", summary_msg, {"type": "diagnosis_card", "diagnosis": ai_diag, "comparison": comparison})

        return {
            "case_id": case_id,
            "status": "READY_FOR_HUMAN_REVIEW",
            "ai_diagnosis": ai_diag,
            "python_findings": python_findings,
            "comparison": comparison
        }

    @staticmethod
    def compare_findings(ai_diag: Dict[str, Any], python_findings: list) -> Dict[str, Any]:
        """Calculates agreement between AI diagnosis and deterministic Python rule checkers."""
        if not python_findings:
            return {
                "status": "PARTIAL AGREEMENT",
                "details": "AI synthesized diagnosis based on CLI evidence; no specific Python rule failure triggered."
            }

        ai_cause_raw = ai_diag.get("root_cause", "")
        ai_cause = (" ".join(ai_cause_raw) if isinstance(ai_cause_raw, list) else str(ai_cause_raw)).lower()
        py_causes = " ".join([str(f.get("rule_id", "")) + " " + str(f.get("description", "")) for f in python_findings]).lower()

        # Check semantic overlap
        keywords = ["route", "vlan", "trunk", "gateway", "ip", "subnet", "interface", "down", "acl", "dhcp"]
        ai_matches = [k for k in keywords if k in ai_cause]
        py_matches = [k for k in keywords if k in py_causes]

        common = set(ai_matches).intersection(set(py_matches))
        if common:
            return {
                "status": "AGREEMENT",
                "matched_domains": list(common),
                "details": f"Both AI and Python Rule Engine agree on fault domain: {', '.join(common)}."
            }
        else:
            return {
                "status": "CONFLICT",
                "details": f"AI identified '{ai_cause}', while Python Rule Engine flagged '{python_findings[0].get('rule_id')}'. Human review required."
            }
