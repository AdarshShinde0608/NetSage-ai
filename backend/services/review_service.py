"""
Review Service — NetSage AI
Enforces the Mandatory Human Review Gate according to Section 19.
Records ACCEPT / EDIT / REJECT decisions and updates case state.
"""
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from ..database.database import get_db_connection
from .conversation_manager import ConversationManager


class ReviewService:

    @classmethod
    def submit_review(
        cls,
        case_id: str,
        decision: str,
        final_diagnosis: Optional[str] = None,
        correction_reason: Optional[str] = None,
        reviewer: str = "Network Administrator"
    ) -> Dict[str, Any]:
        """
        Processes human review of AI diagnosis:
        - ACCEPTED: Moves state to FIX_IN_PROGRESS, provides fix commands.
        - EDITED: Records correction in audit trail, moves state to FIX_IN_PROGRESS.
        - REJECTED: Moves state back to COLLECTING_EVIDENCE for further investigation.
        """
        case_data = ConversationManager.get_case(case_id)
        if not case_data:
            raise ValueError(f"Case {case_id} not found")

        diag = case_data.get("diagnosis") or {}
        orig_diag = diag.get("root_cause", "Initial AI Diagnosis")
        final_diag_text = final_diagnosis or orig_diag

        decision_upper = decision.upper()
        now = datetime.now(timezone.utc).isoformat()

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO human_reviews (
                case_id, decision, original_diagnosis, final_diagnosis,
                correction_reason, reviewer, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                case_id, decision_upper, orig_diag, final_diag_text,
                correction_reason or "", reviewer, now
            ))

            # Audit logging
            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'HUMAN_REVIEW_RECORDED', ?, ?, ?)
            """, (
                case_id, reviewer,
                json.dumps({
                    "decision": decision_upper,
                    "original": orig_diag,
                    "final": final_diag_text,
                    "reason": correction_reason or ""
                }),
                now
            ))
            conn.commit()
        finally:
            conn.close()

        # Update case state based on decision
        if decision_upper in ("ACCEPTED", "EDITED"):
            new_status = "FIX_IN_PROGRESS"
            ConversationManager.update_case_status(case_id, new_status, f"Human approved diagnosis with decision {decision_upper}")
            
            # Post guidance message with copyable Packet Tracer fix commands
            fix_steps = diag.get("fix_steps") or ["Apply corrected configuration to affected device."]
            steps_formatted = "\n".join([f"{i+1}. `{step}`" if not step.startswith("`") else f"{i+1}. {step}" for i, step in enumerate(fix_steps)])
            
            guide_msg = (
                f"### ✅ Diagnosis Approved ({decision_upper})\n\n"
                f"**Approved Root Cause:** {final_diag_text}\n\n"
                f"#### 🛠️ Guided Remediation Steps for Cisco Packet Tracer:\n"
                f"{steps_formatted}\n\n"
                f"Once applied in Packet Tracer, please run a verification command (e.g. `ping` or `show ip route`) and paste the output below."
            )
            ConversationManager.add_message(case_id, "assistant", guide_msg, {"type": "fix_guidance", "fix_steps": fix_steps})

        else:  # REJECTED
            new_status = "COLLECTING_EVIDENCE"
            ConversationManager.update_case_status(case_id, new_status, "Human rejected diagnosis. Re-entering evidence collection.")
            
            reject_msg = (
                f"### ❌ Diagnosis Rejected by Reviewer\n\n"
                f"**Reason:** {correction_reason or 'Diagnosis did not match physical or logical lab expectations.'}\n\n"
                f"Let's gather additional evidence. Please provide more details or paste output from additional `show` commands."
            )
            ConversationManager.add_message(case_id, "assistant", reject_msg, {"type": "rejection_notice"})

        return {
            "case_id": case_id,
            "decision": decision_upper,
            "status": new_status,
            "final_diagnosis": final_diag_text,
            "reviewer": reviewer,
            "timestamp": now
        }
