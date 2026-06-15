from fastapi import APIRouter

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.workflow import run_medical_workflow

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    return run_medical_workflow(req)
