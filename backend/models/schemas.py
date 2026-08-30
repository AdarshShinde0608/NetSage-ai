"""
NetSage AI — Pydantic Data Models & Schemas
Conforms strictly to Section 15 of Revised AI-First Architecture.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Message(BaseModel):
    id: Optional[str] = None
    case_id: str
    role: str  # "user" | "assistant" | "system"
    text: str
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Optional[Dict[str, Any]] = None


class Evidence(BaseModel):
    id: Optional[str] = None
    case_id: str
    device: Optional[str] = "Device"
    command: Optional[str] = "CLI Evidence"
    raw_output: str
    parsed_output: Optional[Dict[str, Any]] = None
    source: Optional[str] = "user_paste"  # "user_paste" | "pkt_file" | "verification"
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())


class PythonFinding(BaseModel):
    rule_id: str
    rule_name: str
    status: str  # "PASS" | "FAIL" | "INCONCLUSIVE" | "INFO"
    severity: str = "Medium"
    evidence: str
    affected_components: Optional[List[str]] = []
    details: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())


class AIDiagnosis(BaseModel):
    case_id: str
    status: str = "READY_FOR_HUMAN_REVIEW"  # "READY_FOR_HUMAN_REVIEW" | "INSUFFICIENT_EVIDENCE" | "RESOLVED"
    root_cause: str
    confidence: float = 0.85
    osi_layer: str = "Layer 3"
    severity: str = "High"
    evidence: List[str] = []
    python_findings: List[str] = []
    next_command: Optional[str] = None
    fix_steps: List[str] = []
    needs_more_information: bool = False
    raw_ai_response: Optional[Dict[str, Any]] = None


class HumanReview(BaseModel):
    case_id: str
    decision: str  # "ACCEPTED" | "EDITED" | "REJECTED"
    edited_diagnosis: Optional[str] = None
    reason: Optional[str] = None
    reviewer: Optional[str] = "Human Operator"
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Verification(BaseModel):
    case_id: str
    command: Optional[str] = "ping / show verification"
    output: str
    checks: Optional[Dict[str, Any]] = {}
    final_status: str = "PASS"  # "PASS" | "FAIL"
    summary: Optional[str] = None
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())


class AuditEvent(BaseModel):
    case_id: str
    event_type: str  # "CASE_CREATED" | "EVIDENCE_ADDED" | "DIAGNOSIS_GENERATED" | "HUMAN_REVIEWED" | "FIX_APPLIED" | "VERIFIED"
    actor: str  # "AI" | "Human" | "System"
    payload: Dict[str, Any]
    timestamp: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Case(BaseModel):
    case_id: str
    title: Optional[str] = "Network Issue"
    symptom: str
    topology: Optional[str] = ""
    category: Optional[str] = "General"
    severity: Optional[str] = "Medium"
    status: str = "NEW"  # NEW, UNDERSTANDING_SYMPTOM, COLLECTING_EVIDENCE, ANALYZING, READY_FOR_REVIEW, FIX_IN_PROGRESS, VERIFYING, RESOLVED
    created_at: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: Optional[str] = Field(default_factory=lambda: datetime.utcnow().isoformat())
    messages: Optional[List[Message]] = []
    evidence_list: Optional[List[Evidence]] = []
    python_findings: Optional[List[PythonFinding]] = []
    diagnosis: Optional[AIDiagnosis] = None
    review: Optional[HumanReview] = None
    verification: Optional[Verification] = None


# ─── API Request / Response Models ──────────────────────────────────────────

class ChatStartRequest(BaseModel):
    symptom: Optional[str] = None
    topology: Optional[str] = None
    case_id: Optional[str] = None
    model: Optional[str] = None
    skill_level: Optional[str] = None


class ChatMessageRequest(BaseModel):
    case_id: str
    message: str
    evidence: Optional[str] = None
    device: Optional[str] = None
    command: Optional[str] = None
    model: Optional[str] = None
    skill_level: Optional[str] = None
    topology_context: Optional[str] = None


class EvidenceRequest(BaseModel):
    case_id: str
    device: Optional[str] = "Device"
    command: Optional[str] = "CLI Command"
    raw_output: str
    source: Optional[str] = "user_paste"


class NextQuestionRequest(BaseModel):
    case_id: str


class DiagnoseRequest(BaseModel):
    case_id: str


class ReviewRequest(BaseModel):
    decision: str  # "ACCEPTED" | "EDITED" | "REJECTED"
    edited_diagnosis: Optional[str] = None
    reason: Optional[str] = None
    reviewer: Optional[str] = "Human Operator"


class VerificationRequest(BaseModel):
    command: Optional[str] = "ping"
    output: str
    checks: Optional[Dict[str, Any]] = None


class DashboardSummary(BaseModel):
    total_cases: int
    cases_by_status: Dict[str, int]
    cases_by_category: Dict[str, int]
    severity_distribution: Dict[str, int]
    agreement_rate: float
    human_decisions: Dict[str, int]
    ai_corrections_count: int
    avg_evidence_per_case: float
    resolved_count: int
