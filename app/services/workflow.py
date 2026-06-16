from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from app.schemas.chat import ChatRequest, ChatResponse, DepartmentScore
from app.services.medical_rules import (
    build_followup_question,
    build_safety_text,
    detect_intent,
    detect_risk_flags,
    evaluate_slot_completeness,
    extract_slots,
    score_departments,
    slots_to_text,
)
from app.services.session_manager import append_turn, load_session, merge_slots, save_session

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
    previous_slots: dict
    current_slots: dict
    slots: dict
    missing_slots: list[str]
    status: str
    risk_flags: list[str]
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
    current_slots = extract_slots(message)
    merged_slots = merge_slots(state.get("previous_slots", {}), current_slots)
    context_text = f"{slots_to_text(merged_slots)} {message}"
    risk_flags = detect_risk_flags(context_text, merged_slots)
    status, missing_slots = evaluate_slot_completeness(state["intent"], merged_slots, risk_flags)

    state["current_slots"] = current_slots
    state["slots"] = merged_slots
    state["risk_flags"] = risk_flags
    state["status"] = status
    state["missing_slots"] = missing_slots
    state["department_candidates"] = score_departments(context_text)
    return state


def knowledge_agent(state: MedicalState) -> MedicalState:
    context_text = f"{slots_to_text(state.get('slots', {}))} {state['user_input']}"
    state["retrieved_docs"] = [
        {
            "title": "基础导诊安全提示",
            "content": build_safety_text(context_text),
        }
    ]
    return state


def response_agent(state: MedicalState) -> MedicalState:
    intent = state.get("intent", "guide_patient")
    docs = state.get("retrieved_docs", [])
    safety_text = docs[0]["content"] if docs else build_safety_text(state["user_input"])

    if intent == "appointment":
        state["status"] = "collecting"
        state["final_answer"] = "我可以帮你整理挂号信息。请补充科室、就诊日期和时间段，我再继续确认。"
    elif intent == "report_explain":
        state["status"] = "collecting"
        state["final_answer"] = "我可以帮你解读报告。请把检查结果文字贴给我，我会先解释指标含义，再提示是否需要结合医生判断。"
    elif state.get("status") == "emergency":
        state["final_answer"] = f"你描述的信息里有需要优先处理的风险信号。{safety_text}"
    elif state.get("status") == "collecting":
        question = build_followup_question(state.get("missing_slots", []), state.get("slots", {}))
        state["final_answer"] = f"{question}{safety_text}"
    else:
        departments = state.get("department_candidates", [])
        top = departments[0]["name"] if departments else "相应专科"
        state["status"] = "completed"
        state["final_answer"] = f"根据你目前补充的信息，建议优先考虑 {top}，同时可结合症状变化参考其他候选科室。{safety_text}"
    return state


def route_after_supervisor(state: MedicalState) -> str:
    if state.get("intent") in {"appointment", "report_explain"}:
        return "knowledge"
    return "triage"


def _fallback_workflow(state: MedicalState) -> MedicalState:
    state = supervisor_agent(state)
    if state["intent"] == "guide_patient":
        state = triage_agent(state)
    else:
        state.setdefault("slots", state.get("previous_slots", {}))
        state.setdefault("risk_flags", [])
        state.setdefault("missing_slots", [])
        state.setdefault("department_candidates", [])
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
    session = load_session(req.session_id)
    initial_state: MedicalState = {
        "session_id": req.session_id,
        "user_input": req.message,
        "history": session.get("turns", []),
        "previous_slots": session.get("slots", {}),
        "slots": session.get("slots", {}),
        "department_candidates": session.get("department_candidates", []),
        "retrieved_docs": [],
        "missing_slots": [],
        "risk_flags": session.get("risk_flags", []),
        "status": session.get("status", "collecting"),
    }
    state = GRAPH.invoke(initial_state) if GRAPH is not None else _fallback_workflow(initial_state)

    append_turn(session, "user", req.message)
    append_turn(session, "assistant", state["final_answer"])
    session["slots"] = state.get("slots", {})
    session["intent"] = state.get("intent", "guide_patient")
    session["risk_flags"] = state.get("risk_flags", [])
    session["department_candidates"] = state.get("department_candidates", [])
    session["status"] = state.get("status", "completed")
    save_session(session)

    return ChatResponse(
        session_id=req.session_id,
        answer=state["final_answer"],
        intent=state["intent"],
        slots=state.get("slots", {}),
        departments=[DepartmentScore(**item) for item in state.get("department_candidates", [])],
        trace_id=state["trace_id"],
        status=state.get("status", "completed"),
        missing_slots=state.get("missing_slots", []),
    )
