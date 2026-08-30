"""
Human Review & Verification Models — NetSage AI
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class HumanReviewRequest(BaseModel):
    decision: str # ACCEPTED, EDITED, REJECTED
    original_diagnosis: Optional[str] = None
    final_diagnosis: str
    correction_reason: Optional[str] = None
    reviewer: Optional[str] = "Network Administrator"


class HumanReviewResponse(BaseModel):
    review_id: int
    case_id: str
    decision: str
    original_diagnosis: Optional[str]
    final_diagnosis: str
    correction_reason: Optional[str]
    reviewer: str
    timestamp: str


class VerificationRequest(BaseModel):
    tests: Optional[Dict[str, Any]] = None # e.g. {"ping": "PASS", "route_present": true, "interface_status": "UP"}
    test_output: Optional[str] = None
    notes: Optional[str] = None


class VerificationResponse(BaseModel):
    verification_id: int
    case_id: str
    tests: Dict[str, Any]
    result: str # PASS, FAIL
    status: str # RESOLVED, UNRESOLVED
    notes: Optional[str]
    timestamp: str
