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
    "物生地",
    "物生政",
    "物政地",
    "史政地",
    "史政生",
    "史地生",
    "物理",
    "历史",
    "理科",
    "文科",
    "物化生",
    "物化地",
    "物化政",
    "物生地",
    "物生政",
    "物政地",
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
GOALS = ["好就业", "就业", "考公", "考研", "稳定", "高薪", "赚钱", "深造", "出国", "离家近"] + GOALS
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


def _keyword_spans(text: str, keyword: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    start = 0
    while True:
        index = text.find(keyword, start)
        if index == -1:
            return spans
        spans.append((index, index + len(keyword)))
        start = index + 1


def _overlaps(span: tuple[int, int], excluded_spans: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(start < excluded_end and excluded_start < end for excluded_start, excluded_end in excluded_spans)


def _first_keyword(
    text: str,
    keywords: list[str],
    excluded_spans: list[tuple[int, int]] | None = None,
) -> str | None:
    excluded_spans = excluded_spans or []
    best: tuple[int, int, str] | None = None
    for keyword in keywords:
        for start, end in _keyword_spans(text, keyword):
            if _overlaps((start, end), excluded_spans):
                continue
            candidate = (start, -len(keyword), keyword)
            if best is None or candidate < best:
                best = candidate
    return best[2] if best else None


def _extract_score(text: str) -> int | None:
    patterns = [
        r"(?<!\d)([3-7]\d{2})(?!\d)\s*分",
        r"(?:考了|分数|高考)\s*([3-7]\d{2})(?!\d)",
        rf"(?:{'|'.join(SUBJECTS)})\s*([3-7]\d{{2}})(?!\d)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return int(match.group(1))
    return None


def _extract_rank(text: str) -> int | None:
    patterns = [
        r"(?:位次|排名|排位)\s*(\d{4,7})(?!\d)",
        r"(?<!\d)(\d{4,7})\s*(?:名|位)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return int(match.group(1))
    return None


def _extract_province(text: str) -> str | None:
    best: tuple[int, int, str] | None = None
    for province in PROVINCES:
        escaped = re.escape(province)
        context_patterns = [
            rf"{escaped}\s*(?:考生|高考|卷|省份)",
            rf"(?:来自|省份)\s*{escaped}",
            rf"在\s*{escaped}\s*高考",
            rf"^{escaped}\s*(?:{'|'.join(SUBJECTS)})?\s*(?:[3-7]\d{{2}}|位次|排名|排位)",
        ]
        for pattern in context_patterns:
            match = re.search(pattern, text)
            if match:
                start = text.find(province, match.start(), match.end())
                candidate = (start, -len(province), province)
                if best is None or candidate < best:
                    best = candidate
    return best[2] if best else None


def _extract_avoidance_match(text: str) -> tuple[str, tuple[int, int]] | None:
    patterns = [
        r"(?:别去|不要去|不想去|不去|不想学|不考虑|不要|不接受|排斥|讨厌)([^，。,.；; ]{2,8})",
        r"千万别(?:去|学)?([^，。,.；; ]{2,8})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            candidate = match.group(1)
            for interest in INTERESTS:
                if interest in candidate:
                    start = text.find(interest, match.start(1), match.end(1))
                    return interest, (start, start + len(interest))
            return candidate, match.span(1)
    for interest in INTERESTS:
        for start, end in _keyword_spans(text, interest):
            suffix = text[end : end + 3]
            if suffix.startswith("不要") or suffix.startswith("不考虑") or suffix.startswith("不想学"):
                return interest, (start, end)
    return None


def _extract_region(text: str, excluded_spans: list[tuple[int, int]] | None = None) -> str | None:
    excluded_spans = excluded_spans or []
    for pattern in [r"(?:想去|想在|留在|去|最好)\s*([^，。?.；; ]{1,12})"]:
        for match in re.finditer(pattern, text):
            if _overlaps(match.span(), excluded_spans):
                continue
            region = _first_keyword(match.group(1), REGIONS)
            if region:
                return region
    for pattern in [r"(?:想去|想在|留在|去|最好)\s*([^，。,.；; ]{1,12})"]:
        for match in re.finditer(pattern, text):
            if _overlaps(match.span(), excluded_spans):
                continue
            region = _first_keyword(match.group(1), REGIONS)
            if region:
                return region
    return None


def extract_slots(text: str) -> dict[str, Any]:
    slots: dict[str, Any] = {}

    province = _extract_province(text)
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

    avoidance_match = _extract_avoidance_match(text)
    avoidance_spans = [avoidance_match[1]] if avoidance_match else []

    interest = _first_keyword(text, INTERESTS, excluded_spans=avoidance_spans)
    if interest:
        slots["interest"] = interest

    if avoidance_match:
        slots["avoidance"] = avoidance_match[0]

    region = _extract_region(text, excluded_spans=avoidance_spans)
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
