from app.chat.slot_extractor import extract_slots, missing_slots, ready_for_analysis


def test_extracts_province_score_rank_subject_family_region_and_goal():
    slots = extract_slots("湖北物理580，位次28000，普通家庭，想在武汉好就业")

    assert slots["province"] == "湖北"
    assert slots["score"] == 580
    assert slots["rank"] == 28000
    assert slots["subject"] == "物理"
    assert slots["family"] == "普通家庭"
    assert slots["region"] == "武汉"
    assert slots["goal"] == "好就业"


def test_extracts_interest_and_avoidance():
    slots = extract_slots("想学计算机，千万别去土木，最好江浙沪")

    assert slots["interest"] == "计算机"
    assert slots["avoidance"] == "土木"
    assert slots["region"] == "江浙沪"


def test_missing_slots_requires_minimum_analysis_fields():
    slots = {"province": "河南", "score": 560}

    assert ready_for_analysis(slots) is False
    assert missing_slots(slots) == ["核心诉求"]


def test_rank_can_replace_score_for_analysis():
    slots = {"province": "湖北", "rank": 28000, "goal": "就业"}

    assert ready_for_analysis(slots) is True
    assert missing_slots(slots) == []
