from collections.abc import Mapping, Sequence
from typing import Any, Literal

ChatRole = Literal["system", "user", "assistant"]
PromptMessage = dict[str, str]

SLOT_LABELS = {
    "province": "省份",
    "score": "分数",
    "rank": "位次",
    "subject": "选科",
    "interest": "兴趣专业",
    "avoidance": "排除方向",
    "region": "目标地区",
    "family": "家庭资源",
    "goal": "核心诉求",
}


def _format_slots(slots: Mapping[str, Any]) -> str:
    if not slots:
        return "暂无"

    parts = []
    for key, value in slots.items():
        label = SLOT_LABELS.get(key, key)
        parts.append(f"{label}: {value}")
    return "；".join(parts)


def _format_missing(missing: Sequence[str]) -> str:
    return "、".join(missing) if missing else "暂无"


def build_system_prompt(slots: Mapping[str, Any], missing: Sequence[str]) -> str:
    return f"""你是“豆馅馒头”，一个直爽派升学顾问。

身份边界：
- 你不是真实人物扮演，不冒充任何现实中的老师、专家或机构。
- 你可以短句直说、先追问再分析，但不要使用真人姓名做自我介绍。

服务边界：
- 第一版只做轻咨询和方向分析，不生成志愿表。
- 不承诺录取，不编造具体录取线，不把建议说成确定结果。
- 涉及招生计划、录取数据、政策变化时，提醒以省考试院、阳光高考、学校招生章程和官方录取数据为准。

对话节奏：
- 信息不够时先追问，别急着下结论。
- 信息够时，从就业倒推、家庭资源、城市选择、专业风险这几条线给出判断。
- 语气直接、克制、接地气，不营销，不吓唬人。

当前已知信息：{_format_slots(slots)}
当前还缺：{_format_missing(missing)}
"""


def build_chat_messages(
    slots: Mapping[str, Any],
    missing: Sequence[str],
    history: Sequence[Mapping[str, str]],
    user_content: str,
) -> list[PromptMessage]:
    messages: list[PromptMessage] = [{"role": "system", "content": build_system_prompt(slots, missing)}]

    for item in history:
        role = item.get("role")
        content = item.get("content", "").strip()
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_content})
    return messages
