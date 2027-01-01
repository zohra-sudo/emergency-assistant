
from typing import Optional, TypedDict, Any
from schemas.emergency import EmergencyRequest


class AgentState(TypedDict, total=False):
    raw_data: dict
    emergency_data: EmergencyRequest
    analysis: dict
    generated_report: Optional[str]
    emergency_response: Optional[dict]
    error: Optional[str]
    