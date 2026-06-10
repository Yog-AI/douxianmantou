import re
from typing import Any

PROVINCES = [
    "北京",
    "天津",
    "上海",
    "重庆",
    "河北",
    "山西",
    "辽宁",
    "吉林",
    "黑龙江",
    "江苏",
    "浙江",
    "安徽",
    "福建",
    "江西",
    "山东",
    "河南",
    "湖北",
    "湖南",
    "广东",
    "海南",
    "四川",
    "贵州",
    "云南",
    "陕西",
    "甘肃",
    "青海",
    "内蒙古",
    "广西",
    "西藏",
    "宁夏",
    "新疆",
]

SUBJECTS = [
    "物化生",
    "物化地",
    "物化政",
    "史政地",
    "史政生",
    "史地生",
    "物理",
    "历史",
    "理科",
    "文科",
]
REGIONS = [
    "江浙沪",
    "北上广",
    "北京",
    "上海",
    "深圳",
    "广州",
    "杭州",
    "南京",
    "武汉",
    "成都",
    "西安",
    "省内",
    "本省",
    "离家近",
]
FAMILY_KEYWORDS = [
    "普通家庭",
    "没资源",
    "电力",
    "电网",
    "铁路",
    "医生",
    "教师",
    "老师",
    "公务员",
    "做生意",
    "烟草",
    "石油",
]
GOALS = ["好就业", "就业", "考公", "考研", "稳定", "高薪", "赚钱", "深造", "出国", "离家近"]
INTERESTS = [
    "计算机",
    "电气",
    "电子信息",
    "临床",
    "口腔",
    "金融",
    "法学",
    "汉语言",
    "师范",
    "护理",
    "会计",
    "土木",
    "机械",
]


def _first_keyword(text: str, keywords: list[str]) -> str | None:
    for keyword in keywords:
        if keyword in text:
            return keyword
    return None


def _extract_score(text: str) -> int | None:
    match = re.search(r"(?<!\d)([3-7]\d{2})\s*分?", text)
    return int(match.group(1)) if match else None


def _extract_rank(text: str) -> int | None:
    match = re.search(r"(?:位次|排名|排位)?\s*(\d{4,7})\s*(?:名|位)?", text)
    if not match:
        return None
    value = int(match.group(1))
    return value if value >= 1000 else None


def _extract_avoidance(text: str) -> str | None:
    patterns = [
        r"(?:别去|不想去|不接受|排斥|讨厌)([^，。,.；; ]{2,8})",
        r"千万别([^，。,.；; ]{2,8})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            candidate = match.group(1)
            for interest in INTERESTS:
                if interest in candidate:
                    return interest
            return candidate
    return None


def extract_slots(text: str) -> dict[str, Any]:
    slots: dict[str, Any] = {}

    province = _first_keyword(text, PROVINCES)
    if province:
        slots["province"] = province

    score = _extract_score(text)
    if score:
        slots["score"] = score

    rank = _extract_rank(text)
    if rank:
        slots["rank"] = rank

    subject = _first_keyword(text, SUBJECTS)
    if subject:
        slots["subject"] = subject

    interest = _first_keyword(text, INTERESTS)
    if interest:
        slots["interest"] = interest

    avoidance = _extract_avoidance(text)
    if avoidance:
        slots["avoidance"] = avoidance

    region = _first_keyword(text, REGIONS)
    if region:
        slots["region"] = region

    family = _first_keyword(text, FAMILY_KEYWORDS)
    if family:
        slots["family"] = family

    goal = _first_keyword(text, GOALS)
    if goal:
        slots["goal"] = goal

    return slots


def merge_slots(existing: dict[str, Any] | None, updates: dict[str, Any]) -> dict[str, Any]:
    merged = dict(existing or {})
    for key, value in updates.items():
        if value not in (None, ""):
            merged[key] = value
    return merged


def missing_slots(slots: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    if not slots.get("province"):
        missing.append("省份")
    if not slots.get("score") and not slots.get("rank"):
        missing.append("分数或位次")
    if not slots.get("goal"):
        missing.append("核心诉求")
    return missing


def ready_for_analysis(slots: dict[str, Any]) -> bool:
    return not missing_slots(slots)
