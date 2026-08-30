"""
Conversation Manager Service — NetSage AI
Maintains case state, conversation messages, and state transitions according to Section 14.

State Machine:
NEW -> UNDERSTANDING_SYMPTOM -> COLLECTING_EVIDENCE <-> ANALYZING -> READY_FOR_REVIEW
    -> ACCEPTED / EDITED -> FIX_IN_PROGRESS -> VERIFYING -> RESOLVED
    -> REJECTED -> COLLECTING_EVIDENCE
"""
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from ..database.database import get_db_connection
from ..models.schemas import Case, Message


class ConversationManager:

    @staticmethod
    def start_session(symptom: Optional[str] = None, topology: Optional[str] = None, case_id: Optional[str] = None) -> Dict[str, Any]:
        """Initialize a new troubleshooting case/session."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cid = case_id or f"NET-CHAT-{uuid.uuid4().hex[:6].upper()}"
            now = datetime.now(timezone.utc).isoformat()
            
            symptom_text = symptom or "Troubleshooting session started"
            status = "UNDERSTANDING_SYMPTOM" if symptom else "NEW"

            cursor.execute("""
            INSERT OR REPLACE INTO cases (
                case_id, category, symptom, topology, device,
                show_command, show_output, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                cid, "General", symptom_text, topology or "", "Unknown",
                "", "", status, now, now
            ))

            welcome_msg = (
                "Hello! I am NetSage AI, your evidence-based network troubleshooting assistant for Cisco Packet Tracer labs.\n\n"
                "Please describe what is not working in your network (for example: *'PC1 cannot reach Server 192.168.30.10'* or *'PC2 is not getting a DHCP IP address'*)."
            ) if not symptom else (
                f"I understand the symptom: **{symptom_text}**.\n\n"
                "Let's isolate the root cause systematically. To start, is the client device able to ping its local default gateway?"
            )

            cursor.execute("""
            INSERT INTO messages (case_id, role, text, timestamp)
            VALUES (?, 'assistant', ?, ?)
            """, (cid, welcome_msg, now))

            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'SESSION_STARTED', 'System', ?, ?)
            """, (cid, json.dumps({"symptom": symptom_text}), now))

            conn.commit()

            return {
                "case_id": cid,
                "status": status,
                "symptom": symptom_text,
                "message": welcome_msg,
                "created_at": now
            }
        finally:
            conn.close()

    @staticmethod
    def get_case(case_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete case data including messages, evidence, findings, and review status."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
            case_row = cursor.fetchone()
            if not case_row:
                return None

            case_data = dict(case_row)

            # Fetch messages
            cursor.execute("SELECT role, text, timestamp, metadata FROM messages WHERE case_id = ? ORDER BY message_id ASC", (case_id,))
            messages = [dict(r) for r in cursor.fetchall()]
            case_data["messages"] = messages

            # Fetch evidence
            cursor.execute("SELECT evidence_id, device, command, output, parsed_json, source, created_at FROM evidence WHERE case_id = ? ORDER BY evidence_id ASC", (case_id,))
            evidence_rows = []
            for r in cursor.fetchall():
                ed = dict(r)
                if ed.get("parsed_json"):
                    try:
                        ed["parsed_output"] = json.loads(ed["parsed_json"])
                    except Exception:
                        ed["parsed_output"] = None
                evidence_rows.append(ed)
            case_data["evidence_list"] = evidence_rows

            # Fetch python findings
            cursor.execute("SELECT rule_id, category, status, severity, confidence, evidence, recommendation, raw_json, created_at FROM python_findings WHERE case_id = ? ORDER BY finding_id ASC", (case_id,))
            case_data["python_findings"] = [dict(r) for r in cursor.fetchall()]

            # Fetch AI diagnosis
            cursor.execute("SELECT * FROM ai_diagnoses WHERE case_id = ? ORDER BY diagnosis_id DESC LIMIT 1", (case_id,))
            diag_row = cursor.fetchone()
            if diag_row:
                diag = dict(diag_row)
                if diag.get("evidence"):
                    try:
                        diag["evidence"] = json.loads(diag["evidence"])
                    except Exception:
                        diag["evidence"] = [diag["evidence"]]
                if diag.get("fix_steps"):
                    try:
                        diag["fix_steps"] = json.loads(diag["fix_steps"])
                    except Exception:
                        diag["fix_steps"] = [diag["fix_steps"]]
                case_data["diagnosis"] = diag
            else:
                case_data["diagnosis"] = None

            # Fetch human review
            cursor.execute("SELECT * FROM human_reviews WHERE case_id = ? ORDER BY review_id DESC LIMIT 1", (case_id,))
            rev_row = cursor.fetchone()
            case_data["review"] = dict(rev_row) if rev_row else None

            # Fetch verification
            cursor.execute("SELECT * FROM verification WHERE case_id = ? ORDER BY verification_id DESC LIMIT 1", (case_id,))
            ver_row = cursor.fetchone()
            case_data["verification"] = dict(ver_row) if ver_row else None

            return case_data
        finally:
            conn.close()

    @staticmethod
    def update_case_status(case_id: str, new_status: str, details: Optional[str] = None):
        """Update case lifecycle state."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute("UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ?", (new_status, now, case_id))
            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'STATE_TRANSITION', 'System', ?, ?)
            """, (case_id, json.dumps({"new_status": new_status, "details": details or ""}), now))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def add_message(case_id: str, role: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Append a message to the conversation."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            meta_json = json.dumps(metadata) if metadata else None
            cursor.execute("""
            INSERT INTO messages (case_id, role, text, metadata, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """, (case_id, role, text, meta_json, now))
            conn.commit()
            return {"role": role, "text": text, "timestamp": now, "metadata": metadata}
        finally:
            conn.close()
