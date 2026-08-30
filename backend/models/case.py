"""
Case Models — NetSage AI
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


class CaseBase(BaseModel):
    case_id: str
    category: str = "General"
    symptom: str
    topology: str
    device: Optional[str] = "R1"
    show_command: Optional[str] = "show running-config"
    show_output: Optional[str] = ""
    expected_fault: Optional[str] = None
    osi_layer: Optional[str] = "Layer 3"
    concept: Optional[str] = None
    severity: Optional[str] = "Medium"
    expected_fix: Optional[str] = None
    verification_command: Optional[str] = "ping"


class CaseCreate(CaseBase):
    pass


class CaseUpdate(BaseModel):
    category: Optional[str] = None
    symptom: Optional[str] = None
    topology: Optional[str] = None
    device: Optional[str] = None
    show_command: Optional[str] = None
    show_output: Optional[str] = None
    status: Optional[str] = None


class CaseResponse(CaseBase):
    status: str = "OPEN"
    created_at: str
    updated_at: str
    evidence: Optional[List[Any]] = []
    python_findings: Optional[List[Any]] = []
    ai_diagnosis: Optional[Any] = None
    comparison: Optional[Any] = None
    review: Optional[Any] = None
    verification: Optional[Any] = None
    audit_logs: Optional[List[Any]] = []


class CaseListResponse(BaseModel):
    total: int
    cases: List[CaseBase]
