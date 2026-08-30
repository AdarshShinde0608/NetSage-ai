"""
Suggest API — NetSage AI
Gemini-powered topology interpretation and command suggestion endpoints.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from ..services.ai_service import AIService

router = APIRouter(prefix="/api/suggest", tags=["AI Suggestions"])


class TopologyRequest(BaseModel):
    topology_text: str


class CommandSuggestRequest(BaseModel):
    symptom: str
    topology_context: Optional[str] = ""


@router.post("/topology")
def interpret_topology(req: TopologyRequest):
    """Interpret a plain-text topology description using Gemini."""
    return AIService.interpret_topology(req.topology_text)


@router.post("/commands")
def suggest_commands(req: CommandSuggestRequest):
    """Given a symptom, suggest the most diagnostic Cisco show commands."""
    return AIService.suggest_commands(req.symptom, req.topology_context or "")
