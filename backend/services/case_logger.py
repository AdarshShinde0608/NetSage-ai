"""
Case Logger Service — NetSage AI
Persists structured traces to file logs and SQLite for full Responsible-AI governance.
"""
import os
import json
from datetime import datetime, timezone
from typing import Dict, Any, List

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG_DIR = os.path.join(_ROOT, "logs")


class CaseLogger:

    @classmethod
    def log_trace(cls, category: str, filename: str, payload: Dict[str, Any]):
        """Write JSON trace to logs subdirectories."""
        try:
            target_dir = os.path.join(LOG_DIR, category)
            os.makedirs(target_dir, exist_ok=True)
            path = os.path.join(target_dir, f"{filename}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, default=str)
        except Exception as e:
            print(f"[CaseLogger Error] Failed to write file log: {e}")
