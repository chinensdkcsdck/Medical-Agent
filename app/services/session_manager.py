from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.redis_store import get_session_data, set_session_data


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_session(session_id: str) -> dict[str, Any]:
    now = _now()
    return {
        "session_id": session_id,
        "created_at": now,
        "updated_at": now,
        "turns": [],
        "slots": {},
        "intent": "guide_patient",
        "risk_flags": [],
        "department_candidates": [],
        "status": "collecting",
    }


def load_session(session_id: str) -> dict[str, Any]:
    return get_session_data(session_id) or new_session(session_id)


def save_session(session: dict[str, Any]) -> None:
    session["updated_at"] = _now()
    set_session_data(session["session_id"], session)


def append_turn(session: dict[str, Any], role: str, content: str) -> None:
    session.setdefault("turns", []).append(
        {
            "role": role,
            "content": content,
            "created_at": _now(),
        }
    )


def merge_slots(existing: dict[str, Any], new_slots: dict[str, Any]) -> dict[str, Any]:
    merged = dict(existing or {})
    for key, value in (new_slots or {}).items():
        if value in (None, "", []):
            continue
        if key == "symptoms":
            symptoms = list(merged.get("symptoms", []))
            for symptom in value:
                if symptom not in symptoms:
                    symptoms.append(symptom)
            merged[key] = symptoms
        else:
            merged[key] = value
    return merged
