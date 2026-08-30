"""
Evidence Models — NetSage AI
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class EvidenceInput(BaseModel):
    device: Optional[str] = "R1"
    command: Optional[str] = "show running-config"
    output: str


class NormalizedEvidence(BaseModel):
    device: str
    command: str
    raw_output: str
    command_type: str
    parsed_data: Dict[str, Any]
