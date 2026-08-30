"""
Verification API Router — NetSage AI
Handles post-fix verification output submission and case resolution (Section 13).
"""
from fastapi import APIRouter, HTTPException
from ..models.schemas import VerificationRequest
from ..services.verification_service import VerificationService
from ..services.conversation_manager import ConversationManager

router = APIRouter(prefix="/api/cases", tags=["Fix Verification"])


@router.post("/{case_id}/verification")
def verify_case_fix(case_id: str, req: VerificationRequest):
    """
    Submit post-fix verification evidence (e.g. ping results, show command).
    Transitions case to RESOLVED upon passing.
    """
    case = ConversationManager.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

    result = VerificationService.verify_fix(
        case_id=case_id,
        verification_output=req.output,
        command=req.command,
        custom_checks=req.checks
    )
    return result
