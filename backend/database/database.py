"""
Database Layer — NetSage AI
SQLite database initialization, schema management, and seeding matching Section 12.2 and Section 15.
"""
import sqlite3
import os
import csv
import json
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

# DB lives in project_root/data/, not inside the source package
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_DB_PATH = os.environ.get(
    "DB_PATH", os.path.join(_ROOT, "data", "netsage.sqlite")
)


def get_db_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH):
    """Create all required tables for NetSage runtime storage."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        # 1. cases
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS cases (
            case_id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            symptom TEXT NOT NULL,
            topology TEXT NOT NULL,
            device TEXT,
            show_command TEXT,
            show_output TEXT,
            expected_fault TEXT,
            osi_layer TEXT,
            concept TEXT,
            severity TEXT,
            expected_fix TEXT,
            verification_command TEXT,
            status TEXT DEFAULT 'NEW',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """)

        # 2. messages (Chat Conversation History)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            role TEXT NOT NULL, -- user, assistant, system
            text TEXT NOT NULL,
            metadata TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 3. evidence
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS evidence (
            evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            device TEXT,
            command TEXT,
            output TEXT NOT NULL,
            parsed_json TEXT,
            source TEXT DEFAULT 'user_paste',
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 4. python_findings
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS python_findings (
            finding_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            rule_id TEXT NOT NULL,
            category TEXT,
            status TEXT NOT NULL,
            severity TEXT,
            confidence REAL,
            evidence TEXT,
            recommendation TEXT,
            raw_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 5. ai_diagnoses
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_diagnoses (
            diagnosis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            root_cause TEXT NOT NULL,
            confidence REAL NOT NULL,
            osi_layer TEXT,
            severity TEXT,
            evidence TEXT,
            next_command TEXT,
            fix_steps TEXT,
            reasoning_summary TEXT,
            raw_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 6. comparisons
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS comparisons (
            comparison_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            status TEXT NOT NULL, -- AGREEMENT, PARTIAL AGREEMENT, CONFLICT, INSUFFICIENT EVIDENCE
            ai_root_cause TEXT,
            python_primary_rule TEXT,
            confidence_match REAL,
            details TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 7. human_reviews
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS human_reviews (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            decision TEXT NOT NULL, -- ACCEPTED, EDITED, REJECTED
            original_diagnosis TEXT,
            final_diagnosis TEXT NOT NULL,
            correction_reason TEXT,
            reviewer TEXT DEFAULT 'Network Administrator',
            timestamp TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 8. verification
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS verification (
            verification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            command TEXT,
            output TEXT NOT NULL,
            tests TEXT,
            result TEXT NOT NULL, -- PASS, FAIL
            status TEXT NOT NULL, -- RESOLVED, UNRESOLVED
            notes TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases (case_id)
        )
        """)

        # 9. audit_logs
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            details TEXT,
            timestamp TEXT NOT NULL
        )
        """)

        conn.commit()
    finally:
        conn.close()


def seed_cases_from_csv(csv_path: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Load cases from CSV into cases table."""
    if not os.path.exists(csv_path):
        return 0

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        count = 0
        now = datetime.now(timezone.utc).isoformat()

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                case_id = row.get("case_id", "").strip()
                if not case_id:
                    continue

                cursor.execute("""
                INSERT OR IGNORE INTO cases (
                    case_id, category, symptom, topology, device,
                    show_command, show_output, expected_fault, osi_layer,
                    concept, severity, expected_fix, verification_command,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    case_id,
                    row.get("category", "General"),
                    row.get("symptom", ""),
                    row.get("topology", ""),
                    row.get("device", "R1"),
                    row.get("show_command", "show running-config"),
                    row.get("show_output", "").replace("\\n", "\n"),
                    row.get("expected_fault", ""),
                    row.get("osi_layer", "Layer 3"),
                    row.get("concept", ""),
                    row.get("severity", "Medium"),
                    row.get("expected_fix", ""),
                    row.get("verification_command", "ping"),
                    "OPEN",
                    now,
                    now
                ))
                count += 1

        conn.commit()
        return count
    finally:
        conn.close()


def seed_responsible_ai_corrections(db_path: str = DEFAULT_DB_PATH):
    """Seed the 5 documented human corrections for Responsible AI requirements."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM human_reviews WHERE decision IN ('EDITED', 'REJECTED')")
        if cursor.fetchone()["count"] >= 5:
            return

        corrections = [
            {
                "case_id": "NET003",
                "decision": "EDITED",
                "original_diagnosis": "Host IP configuration error",
                "final_diagnosis": "Duplicate IP address on PC2 conflicting with PC1 (192.168.1.10)",
                "correction_reason": "AI missed that both PC1 and PC2 share 192.168.1.10; specific IP conflict corrected.",
                "reviewer": "Adarsh (CCNA Instructor)",
                "timestamp": "2025-01-15T10:30:00Z"
            },
            {
                "case_id": "NET008",
                "decision": "EDITED",
                "original_diagnosis": "VLAN 20 not found on switch",
                "final_diagnosis": "Access port Fa0/2 assigned to VLAN 10 instead of VLAN 20",
                "correction_reason": "VLAN 20 existed in database; the port assignment was the actual misconfiguration.",
                "reviewer": "Adarsh (CCNA Instructor)",
                "timestamp": "2025-01-16T14:15:00Z"
            },
            {
                "case_id": "NET012",
                "decision": "REJECTED",
                "original_diagnosis": "Hardware interface failure on G0/0",
                "final_diagnosis": "Interface G0/0 is administratively shut down; needs 'no shutdown'",
                "correction_reason": "Output showed 'administratively down', which is a soft config issue, not a physical hardware failure.",
                "reviewer": "Adarsh (CCNA Instructor)",
                "timestamp": "2025-01-17T09:45:00Z"
            },
            {
                "case_id": "NET021",
                "decision": "EDITED",
                "original_diagnosis": "ACL is missing permit rule for subnet",
                "final_diagnosis": "ACL 101 rule order issue: implicit deny is reached before permit rule for port 80",
                "correction_reason": "Permit rule existed but was placed after a broad deny rule; line sequence corrected.",
                "reviewer": "Adarsh (CCNA Instructor)",
                "timestamp": "2025-01-18T16:20:00Z"
            },
            {
                "case_id": "NET035",
                "decision": "EDITED",
                "original_diagnosis": "NAT translation table full",
                "final_diagnosis": "Missing 'ip nat inside' configuration on interface GigabitEthernet0/1",
                "correction_reason": "NAT pool was correct; inside interface was unflagged, preventing translation creation.",
                "reviewer": "Adarsh (CCNA Instructor)",
                "timestamp": "2025-01-19T11:00:00Z"
            }
        ]

        for c in corrections:
            cursor.execute("""
            INSERT OR REPLACE INTO human_reviews (
                case_id, decision, original_diagnosis, final_diagnosis,
                correction_reason, reviewer, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                c["case_id"], c["decision"], c["original_diagnosis"],
                c["final_diagnosis"], c["correction_reason"], c["reviewer"],
                c["timestamp"]
            ))

            cursor.execute("""
            INSERT INTO audit_logs (case_id, event_type, actor, details, timestamp)
            VALUES (?, 'HUMAN_REVIEW_CORRECTION', ?, ?, ?)
            """, (
                c["case_id"],
                c["reviewer"],
                json.dumps({
                    "decision": c["decision"],
                    "original": c["original_diagnosis"],
                    "final": c["final_diagnosis"],
                    "reason": c["correction_reason"]
                }),
                c["timestamp"]
            ))

        conn.commit()
    finally:
        conn.close()
