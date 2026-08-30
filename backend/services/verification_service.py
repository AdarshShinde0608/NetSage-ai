"""
Verification Service — NetSage AI
Analyzes post-fix verification output, determines PASS/FAIL, and closes cases into the audit log (Section 10 & 14).
"""
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from ..database.database import get_db_connection
from .conversation_manager import ConversationManager
from .evidence_parser import EvidenceParser


class VerificationService:

    @classmethod
    def verify_fix(
        cls,
        case_id: str,
        verification_output: str,
        command: Optional[str] = "ping / show verification",
        custom_checks: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Evaluates post-fix evidence.
        If verification passes -> transitions case to RESOLVED and closes case.
        If verification fails -> requests further investigation.
        """
        parsed_result = EvidenceParser.parse(verification_output, command)
        cmd_type = parsed_result.get("command_type", "")
        
        is_pass = False
        notes = "Verification completed."

        if cmd_type == "ping" or "ping" in (command or "").lower():
            ping_info = parsed_result.get("parsed", {}).get("ping", {})
            if ping_info.get("is_success") or "100 percent" in verification_output or "!!!!!" in verification_output or "Reply from" in verification_output:
                is_pass = True
                notes = "Ping connectivity verified successfully."
            else:
                is_pass = False
                notes = "Ping packets dropped or timed out."
        elif custom_checks and any(custom_checks.values()):
            is_pass = all(bool(v) for v in custom_checks.values())
            notes = "Explicit test checks evaluated."
        else:
            # General output check
            if "down" not in verification_output.lower() and "fail" not in verification_output.lower():
                is_pass = True
                notes = "CLI output confirms expected active state."
            else:
                is_pass = False
                notes = "CLI output indicates remaining issues."

        result_str = "PASS" if is_pass else "FAIL"
        final_case_status = "RESOLVED" if is_pass else "FIX_IN_PROGRESS"
        now = datetime.now(timezone.utc).isoformat()

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO verification (
                case_id, command, output, tests, result, status, notes, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                case_id, command, verification_output,
                json.dumps(custom_checks or parsed_result),
                result_str, final_case_status, notes, now
            ))

            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'VERIFICATION_EXECUTED', 'System', ?, ?)
            """, (
                case_id,
                json.dumps({
                    "result": result_str,
                    "status": final_case_status,
                    "notes": notes
                }),
                now
            ))
            conn.commit()
        finally:
            conn.close()

        # Update case state
        ConversationManager.update_case_status(case_id, final_case_status, f"Verification {result_str}: {notes}")

        # Post message to chat
        if is_pass:
            closing_msg = (
                f"### 🎉 Case Resolved & Verified ({result_str})!\n\n"
                f"**Verification Summary:** {notes}\n\n"
                f"The network issue in Cisco Packet Tracer has been confirmed resolved. The full troubleshooting session, evidence trail, and review decisions have been logged into the Responsible-AI Audit Log."
            )
            ConversationManager.add_message(case_id, "assistant", closing_msg, {"type": "verification_result", "result": "PASS"})
        else:
            retry_msg = (
                f"### ⚠️ Verification Incomplete ({result_str})\n\n"
                f"**Observation:** {notes}\n\n"
                f"The verification test did not pass completely. Please check your Packet Tracer device configuration and submit updated verification output."
            )
            ConversationManager.add_message(case_id, "assistant", retry_msg, {"type": "verification_result", "result": "FAIL"})

        return {
            "case_id": case_id,
            "result": result_str,
            "status": final_case_status,
            "notes": notes,
            "timestamp": now
        }
