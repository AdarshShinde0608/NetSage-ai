"""
Diagnosis & Rule Models — NetSage AI
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class RuleFinding(BaseModel):
    rule_id: str
    category: str
    status: str # PASS, FAIL, ERROR
    severity: str # LOW, MEDIUM, HIGH, CRITICAL, NONE
    confidence: float = 1.0
    evidence: List[str] = []
    recommendation: str = ""
    finding: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class AIDiagnosisOutput(BaseModel):
    root_cause: str
    confidence: float
    osi_layer: str
    severity: str
    evidence: List[str]
    next_command: str
    fix_steps: List[str]
    reasoning_summary: str


class ComparisonOutput(BaseModel):
    status: str # AGREEMENT, PARTIAL AGREEMENT, CONFLICT, INSUFFICIENT EVIDENCE
    ai_root_cause: str
    python_primary_rule: Optional[str] = None
    confidence_match: float
    details: str
