from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from app.schemas.chat import ChatRequest, ChatResponse, DepartmentScore
from app.services.medical_rules import (
    build_safety_text,
    detect_intent,
    extract_slots,
    score_departments,
)

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover - keeps local MVP usable before dependencies are installed.
    END = None
    StateGraph = None


class MedicalState(TypedDict, total=False):
    session_id: str
    user_input: str
    history: list
    intent: str
    slots: dict
    risk_flags: list
    department_candidates: list
    retrieved_docs: list
    tool_result: dict
    trace_id: str
    final_answer: str


def supervisor_agent(state: MedicalState) -> MedicalState:
    state["intent"] = detect_intent(state["user_input"])
    state["trace_id"] = f"trace_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}"
    return state


def triage_agent(state: MedicalState) -> MedicalState:
    message = state["user_input"]
    state["slots"] = extract_slots(message)
    state["department_candidates"] = score_departments(message)
    return state


def knowledge_agent(state: MedicalState) -> MedicalState:
    state["retrieved_docs"] = [
        {
            "title": "\u57fa\u7840\u5bfc\u8bca\u5b89\u5168\u63d0\u793a",
            "content": build_safety_text(state["user_input"]),
        }
    ]
    return state


def response_agent(state: MedicalState) -> MedicalState:
    intent = state.get("intent", "guide_patient")
    docs = state.get("retrieved_docs", [])
    safety_text = docs[0]["content"] if docs else build_safety_text(state["user_input"])

    if intent == "appointment":
        state["final_answer"] = "\u6211\u53ef\u4ee5\u5e2e\u4f60\u6574\u7406\u6302\u53f7\u4fe1\u606f\u3002\u8bf7\u8865\u5145\u79d1\u5ba4\u3001\u5c31\u8bca\u65e5\u671f\u548c\u65f6\u95f4\u6bb5\uff0c\u6211\u518d\u7ee7\u7eed\u786e\u8ba4\u3002"
    elif intent == "report_explain":
        state["final_answer"] = "\u6211\u53ef\u4ee5\u5e2e\u4f60\u89e3\u8bfb\u62a5\u544a\u3002\u8bf7\u628a\u68c0\u67e5\u7ed3\u679c\u6587\u5b57\u8d34\u7ed9\u6211\uff0c\u6211\u4f1a\u5148\u89e3\u91ca\u6307\u6807\u542b\u4e49\uff0c\u518d\u63d0\u793a\u662f\u5426\u9700\u8981\u7ed3\u5408\u533b\u751f\u5224\u65ad\u3002"
    else:
        departments = state.get("department_candidates", [])
        if departments:
            top = departments[0]["name"]
            state["final_answer"] = f"\u6839\u636e\u4f60\u7684\u63cf\u8ff0\uff0c\u5efa\u8bae\u4f18\u5148\u8003\u8651 {top}\uff0c\u540c\u65f6\u53ef\u7ed3\u5408\u75c7\u72b6\u53d8\u5316\u53c2\u8003\u5176\u4ed6\u5019\u9009\u79d1\u5ba4\u3002{safety_text}"
        else:
            state["final_answer"] = f"\u6211\u5148\u5e2e\u4f60\u505a\u521d\u6b65\u5bfc\u8bca\u3002\u8bf7\u8865\u5145\u75c7\u72b6\u6301\u7eed\u65f6\u95f4\u3001\u662f\u5426\u53d1\u70ed\u3001\u662f\u5426\u5455\u5410\u7b49\u4fe1\u606f\u3002{safety_text}"
    return state


def route_after_supervisor(state: MedicalState) -> str:
    if state.get("intent") in {"appointment", "report_explain"}:
        return "knowledge"
    return "triage"


def _fallback_workflow(state: MedicalState) -> MedicalState:
    state = supervisor_agent(state)
    if state["intent"] == "guide_patient":
        state = triage_agent(state)
    state = knowledge_agent(state)
    return response_agent(state)


def _build_graph() -> Any:
    if StateGraph is None:
        return None

    workflow = StateGraph(MedicalState)
    workflow.add_node("supervisor", supervisor_agent)
    workflow.add_node("triage", triage_agent)
    workflow.add_node("knowledge", knowledge_agent)
    workflow.add_node("response", response_agent)
    workflow.set_entry_point("supervisor")
    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {"triage": "triage", "knowledge": "knowledge"},
    )
    workflow.add_edge("triage", "knowledge")
    workflow.add_edge("knowledge", "response")
    workflow.add_edge("response", END)
    return workflow.compile()


GRAPH = _build_graph()


def run_medical_workflow(req: ChatRequest) -> ChatResponse:
    initial_state: MedicalState = {
        "session_id": req.session_id,
        "user_input": req.message,
        "history": [],
        "slots": {},
        "department_candidates": [],
        "retrieved_docs": [],
    }
    state = GRAPH.invoke(initial_state) if GRAPH is not None else _fallback_workflow(initial_state)

    return ChatResponse(
        session_id=req.session_id,
        answer=state["final_answer"],
        intent=state["intent"],
        slots=state.get("slots", {}),
        departments=[DepartmentScore(**item) for item in state.get("department_candidates", [])],
        trace_id=state["trace_id"],
    )
