from __future__ import annotations


RISK_KEYWORDS = {
    "\u80f8\u75db": "\u5982\u6709\u80f8\u75db\u3001\u547c\u5438\u56f0\u96be\u3001\u51fa\u51b7\u6c57\u7b49\u60c5\u51b5\uff0c\u8bf7\u7acb\u5373\u6025\u8bca\u5c31\u533b\u3002",
    "\u547c\u5438\u56f0\u96be": "\u5982\u6709\u80f8\u75db\u3001\u547c\u5438\u56f0\u96be\u3001\u610f\u8bc6\u969c\u788d\u7b49\u60c5\u51b5\uff0c\u8bf7\u7acb\u5373\u6025\u8bca\u5c31\u533b\u3002",
    "\u610f\u8bc6\u969c\u788d": "\u5982\u6709\u610f\u8bc6\u969c\u788d\u3001\u62bd\u6410\u3001\u660f\u8ff7\u7b49\u60c5\u51b5\uff0c\u8bf7\u7acb\u5373\u6025\u8bca\u5c31\u533b\u3002",
    "\u5927\u51fa\u8840": "\u5982\u6709\u5927\u51fa\u8840\u3001\u9ed1\u4fbf\u3001\u5455\u8840\u7b49\u60c5\u51b5\uff0c\u8bf7\u7acb\u5373\u6025\u8bca\u5c31\u533b\u3002",
    "\u9ad8\u70ed": "\u5982\u6709\u9ad8\u70ed\u4e0d\u9000\u6216\u7cbe\u795e\u72b6\u6001\u660e\u663e\u53d8\u5dee\uff0c\u8bf7\u53ca\u65f6\u6025\u8bca\u8bc4\u4f30\u3002",
}


DEPARTMENTS = [
    {
        "name": "\u795e\u7ecf\u5185\u79d1",
        "keywords": ["\u5934\u75db", "\u5934\u75bc", "\u5934\u6655", "\u6076\u5fc3", "\u5455\u5410", "\u9ebb\u6728", "\u766b\u75eb", "\u504f\u762b"],
    },
    {
        "name": "\u6d88\u5316\u5185\u79d1",
        "keywords": ["\u80c3\u75db", "\u8179\u75db", "\u6076\u5fc3", "\u5455\u5410", "\u8179\u6cfb", "\u53cd\u9178", "\u6d88\u5316\u4e0d\u826f"],
    },
    {
        "name": "\u547c\u5438\u5185\u79d1",
        "keywords": ["\u54b3\u55fd", "\u54b3\u75f0", "\u53d1\u70ed", "\u80f8\u95f7", "\u6c14\u77ed", "\u547c\u5438\u56f0\u96be"],
    },
    {
        "name": "\u6025\u8bca\u79d1",
        "keywords": ["\u80f8\u75db", "\u547c\u5438\u56f0\u96be", "\u610f\u8bc6\u969c\u788d", "\u9ad8\u70ed", "\u5927\u51fa\u8840", "\u660f\u8ff7"],
    },
    {
        "name": "\u5fc3\u5185\u79d1",
        "keywords": ["\u80f8\u95f7", "\u80f8\u75db", "\u5fc3\u60b8", "\u6c14\u77ed", "\u51fa\u6c57"],
    },
]


def detect_intent(message: str) -> str:
    text = message.lower()
    if any(key in text for key in ["\u6302\u53f7", "\u9884\u7ea6", "\u6539\u7ea6", "\u53d6\u6d88"]):
        return "appointment"
    if any(key in text for key in ["\u62a5\u544a", "\u68c0\u67e5\u5355", "\u8840\u5e38\u89c4", "ct", "mri", "\u5316\u9a8c"]):
        return "report_explain"
    return "guide_patient"


def extract_slots(message: str) -> dict:
    slots: dict[str, object] = {}
    symptoms = [
        "\u5934\u75db",
        "\u5934\u75bc",
        "\u5934\u6655",
        "\u6076\u5fc3",
        "\u5455\u5410",
        "\u53d1\u70ed",
        "\u80f8\u75db",
        "\u54b3\u55fd",
        "\u8179\u75db",
        "\u80f8\u95f7",
        "\u6c14\u77ed",
    ]
    matched_symptoms = [key for key in symptoms if key in message]
    if matched_symptoms:
        slots["symptoms"] = matched_symptoms

    for key in ["\u4e00\u5929", "\u4e24\u5929", "\u4e09\u5929", "\u56db\u5929", "\u4e94\u5929", "\u4e00\u5468", "\u534a\u4e2a\u6708", "\u4e00\u4e2a\u6708"]:
        if key in message:
            slots["duration"] = key
            break

    for key in ["\u7537", "\u5973"]:
        if key in message:
            slots["gender"] = key
            break

    return slots


def score_departments(message: str) -> list[dict]:
    scores = []
    for dept in DEPARTMENTS:
        score = 0.0
        for keyword in dept["keywords"]:
            if keyword in message:
                score += 0.25
        if score == 0.0 and dept["name"] == "\u6025\u8bca\u79d1":
            score = 0.1
        scores.append({"name": dept["name"], "score": round(min(score, 0.99), 2)})
    scores.sort(key=lambda item: item["score"], reverse=True)
    return scores[:3]


def build_safety_text(message: str) -> str:
    for keyword, warning in RISK_KEYWORDS.items():
        if keyword in message:
            return warning
    return "\u4ee5\u4e0a\u5efa\u8bae\u4ec5\u4f9b\u5c31\u533b\u5206\u8bca\u53c2\u8003\uff0c\u4e0d\u80fd\u66ff\u4ee3\u533b\u751f\u8bca\u65ad\u3002"
