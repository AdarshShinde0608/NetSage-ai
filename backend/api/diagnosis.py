"""
Diagnosis & Analysis API Router — NetSage AI
Exposes next-question planning and dual AI + Python diagnostic endpoints (Section 13).
"""
from fastapi import APIRouter, HTTPException
from ..models.schemas import NextQuestionRequest, DiagnoseRequest
from ..services.conversation_manager import ConversationManager
from ..services.evidence_planner import EvidencePlanner
from ..services.python_rule_service import PythonRuleService
from ..services.diagnosis_service import DiagnosisService

router = APIRouter(prefix="/api/analysis", tags=["Analysis & Diagnosis"])


@router.post("/next-question")
def get_next_question(req: NextQuestionRequest):
    """Generates the next targeted evidence request based on accumulated case context."""
    case = ConversationManager.get_case(req.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {req.case_id} not found")

    findings = PythonRuleService.evaluate_case_evidence(req.case_id, case)
    plan = EvidencePlanner.plan_next_step(case, findings)
    return plan


@router.post("/diagnose")
def run_diagnosis(req: DiagnoseRequest):
    """Run dual AI + Python analysis when evidence is sufficient."""
    case = ConversationManager.get_case(req.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {req.case_id} not found")

    result = DiagnosisService.run_diagnosis(req.case_id)
    return result


# Also register on /api/cases for test and client compatibility
cases_diag_router = APIRouter(prefix="/api/cases", tags=["Case Diagnosis Compatibility"])

@cases_diag_router.post("/{case_id}/diagnose")
def run_case_diagnose_compat(case_id: str):
    case = ConversationManager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    return DiagnosisService.run_diagnosis(case_id)

@cases_diag_router.post("/{case_id}/rules")
def run_case_rules_compat(case_id: str):
    case = ConversationManager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    findings = PythonRuleService.evaluate_case_evidence(case_id, case)
    return {
        "case_id": case_id,
        "summary": "PASS" if not findings else "FAIL",
        "findings": findings
    }
