from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Conversation session id")
    message: str = Field(..., min_length=1)


class DepartmentScore(BaseModel):
    name: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    intent: str
    slots: dict
    departments: list[DepartmentScore]
    trace_id: str
    status: str = "completed"
    missing_slots: list[str] = []
