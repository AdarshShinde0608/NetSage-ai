"""
Python Service — NetSage AI
Invokes deterministic Python rule checkers and formats results.
"""
import os
import sys
from typing import Dict, Any, List

# Ensure rules package is in sys.path
RULES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "rules"))
if RULES_DIR not in sys.path:
    sys.path.insert(0, RULES_DIR)

from rule_engine import run_rule_engine


def execute_python_rules(case_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes all applicable deterministic checks and returns standardized findings report.
    """
    return run_rule_engine(case_data)
