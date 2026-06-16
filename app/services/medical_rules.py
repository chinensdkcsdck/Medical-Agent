from __future__ import annotations

import re
from typing import Any


RISK_WARNINGS = {
    "胸痛": "如有胸痛、呼吸困难、出冷汗等情况，请立即急诊就医。",
    "呼吸困难": "如有胸痛、呼吸困难、意识障碍等情况，请立即急诊就医。",
    "意识障碍": "如有意识障碍、抽搐、昏迷等情况，请立即急诊就医。",
    "大出血": "如有大出血、黑便、呕血等情况，请立即急诊就医。",
    "高热": "如有高热不退或精神状态明显变差，请及时急诊评估。",
    "昏迷": "如有昏迷、意识障碍或抽搐，请立即急诊就医。",
    "偏瘫": "如有口角歪斜、肢体无力或偏瘫，请立即急诊评估。",
}


SYMPTOMS = [
    "头痛",
    "头疼",
    "头晕",
    "恶心",
    "呕吐",
    "发热",
    "胸痛",
    "咳嗽",
    "腹痛",
    "胃痛",
    "胸闷",
    "气短",
    "呼吸困难",
    "腹泻",
    "反酸",
    "心悸",
    "麻木",
    "偏瘫",
    "高热",
]


DEPARTMENTS = [
    {
        "name": "神经内科",
        "keywords": ["头痛", "头疼", "头晕", "恶心", "呕吐", "麻木", "癫痫", "偏瘫"],
    },
    {
        "name": "消化内科",
        "keywords": ["胃痛", "腹痛", "恶心", "呕吐", "腹泻", "反酸", "消化不良"],
    },
    {
        "name": "呼吸内科",
        "keywords": ["咳嗽", "咳痰", "发热", "胸闷", "气短", "呼吸困难"],
    },
    {
        "name": "急诊科",
        "keywords": ["胸痛", "呼吸困难", "意识障碍", "高热", "大出血", "昏迷", "偏瘫"],
    },
    {
        "name": "心内科",
        "keywords": ["胸闷", "胸痛", "心悸", "气短", "出汗"],
    },
]


def detect_intent(message: str) -> str:
    text = message.lower()
    if any(key in text for key in ["挂号", "预约", "改约", "取消"]):
        return "appointment"
    if any(key in text for key in ["报告", "检查单", "血常规", "ct", "mri", "化验"]):
        return "report_explain"
    return "guide_patient"


def extract_slots(message: str) -> dict[str, Any]:
    slots: dict[str, Any] = {}
    matched_symptoms = [key for key in SYMPTOMS if key in message]
    if matched_symptoms:
        slots["symptoms"] = matched_symptoms

    duration = _extract_duration(message)
    if duration:
        slots["duration"] = duration

    for key in ["男", "女"]:
        if key in message:
            slots["gender"] = key
            break

    if any(key in message for key in ["发烧", "发热", "高热", "低烧"]):
        slots["fever"] = True
    if any(key in message for key in ["不发烧", "不发热", "没发烧", "没有发烧", "没发热"]):
        slots["fever"] = False

    if any(key in message for key in ["吐", "呕吐", "恶心"]):
        slots["vomiting"] = True
    if any(key in message for key in ["没吐", "不吐", "没有呕吐"]):
        slots["vomiting"] = False

    pain_level = _extract_pain_level(message)
    if pain_level is not None:
        slots["pain_level"] = pain_level

    return slots


def detect_risk_flags(message: str, slots: dict[str, Any] | None = None) -> list[str]:
    flags = [keyword for keyword in RISK_WARNINGS if keyword in message]
    if slots and slots.get("pain_level", 0) >= 8:
        flags.append("剧烈疼痛")
    return list(dict.fromkeys(flags))


def evaluate_slot_completeness(intent: str, slots: dict[str, Any], risk_flags: list[str]) -> tuple[str, list[str]]:
    if risk_flags:
        return "emergency", []
    if intent != "guide_patient":
        return "collecting", []

    missing = []
    if not slots.get("symptoms"):
        missing.append("symptoms")
    if not slots.get("duration"):
        missing.append("duration")

    symptoms = set(slots.get("symptoms") or [])
    if symptoms.intersection({"头痛", "头疼", "头晕"}) and "vomiting" not in slots:
        missing.append("vomiting")
    if symptoms.intersection({"咳嗽", "胸闷", "气短"}) and "fever" not in slots:
        missing.append("fever")

    if missing:
        return "collecting", list(dict.fromkeys(missing))
    return "ready_to_suggest", []


def build_followup_question(missing_slots: list[str], slots: dict[str, Any]) -> str:
    if "symptoms" in missing_slots:
        return "我先帮你做初步导诊。请描述主要不舒服的位置和症状，比如头痛、腹痛、咳嗽或胸闷。"
    if "duration" in missing_slots:
        return "请补充一下症状持续多久了，比如一天、三天或一周。"
    if "vomiting" in missing_slots:
        return "请问有没有恶心、呕吐、肢体麻木无力或明显头晕？"
    if "fever" in missing_slots:
        return "请问有没有发热、咳痰、呼吸困难或胸痛？"
    return "请再补充症状持续时间、严重程度，以及是否伴随发热、呕吐或呼吸困难。"


def score_departments(text: str) -> list[dict[str, Any]]:
    scores = []
    for dept in DEPARTMENTS:
        score = 0.0
        for keyword in dept["keywords"]:
            if keyword in text:
                score += 0.25
        if score == 0.0 and dept["name"] == "急诊科":
            score = 0.1
        scores.append({"name": dept["name"], "score": round(min(score, 0.99), 2)})
    scores.sort(key=lambda item: item["score"], reverse=True)
    return scores[:3]


def build_safety_text(message: str) -> str:
    for keyword, warning in RISK_WARNINGS.items():
        if keyword in message:
            return warning
    return "以上建议仅供就医分诊参考，不能替代医生诊断。"


def slots_to_text(slots: dict[str, Any]) -> str:
    parts = []
    parts.extend(slots.get("symptoms") or [])
    for key in ["duration", "gender"]:
        if slots.get(key):
            parts.append(str(slots[key]))
    if slots.get("fever") is True:
        parts.append("发热")
    if slots.get("vomiting") is True:
        parts.append("呕吐")
    if slots.get("pain_level"):
        parts.append(f"疼痛{slots['pain_level']}分")
    return " ".join(parts)


def _extract_duration(message: str) -> str | None:
    duration_words = [
        "半天",
        "一天",
        "两天",
        "三天",
        "四天",
        "五天",
        "一周",
        "半个月",
        "一个月",
    ]
    for key in duration_words:
        if key in message:
            return key

    match = re.search(r"(\d+)\s*(天|周|个月|小时)", message)
    if match:
        return "".join(match.groups())
    return None


def _extract_pain_level(message: str) -> int | None:
    match = re.search(r"(\d{1,2})\s*分", message)
    if not match:
        return None
    value = int(match.group(1))
    if 0 <= value <= 10:
        return value
    return None
