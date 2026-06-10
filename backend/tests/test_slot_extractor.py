from app.chat.slot_extractor import extract_slots, merge_slots, missing_slots, ready_for_analysis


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


def test_score_does_not_read_rank_prefix_as_score():
    slots = extract_slots("湖北物理，位次58000，想就业")

    assert "score" not in slots
    assert slots["rank"] == 58000


def test_score_requires_score_context_or_score_unit():
    assert extract_slots("湖北物理，考了580，想就业")["score"] == 580
    assert extract_slots("湖北物理，分数580，想就业")["score"] == 580
    assert extract_slots("湖北物理，高考580，想就业")["score"] == 580
    assert extract_slots("湖北物理，580分，想就业")["score"] == 580


def test_rank_requires_rank_context_or_unit():
    assert extract_slots("位次58000")["rank"] == 58000
    assert extract_slots("排名58000")["rank"] == 58000
    assert extract_slots("排位58000")["rank"] == 58000
    assert extract_slots("58000名")["rank"] == 58000
    assert extract_slots("58000位")["rank"] == 58000
    assert "rank" not in extract_slots("2026年想去上海")


def test_keyword_extraction_prefers_text_order():
    slots = extract_slots("历史物理都可以，想就业")

    assert slots["subject"] == "历史"


def test_interest_ignores_avoidance_span():
    slots = extract_slots("想学电子信息，不想去计算机")

    assert slots["interest"] == "电子信息"
    assert slots["avoidance"] == "计算机"


def test_avoidance_only_major_does_not_become_interest():
    slots = extract_slots("千万别去土木")

    assert slots["avoidance"] == "土木"
    assert "interest" not in slots


def test_additional_avoidance_phrases():
    assert extract_slots("不想学计算机")["avoidance"] == "计算机"
    assert extract_slots("不考虑土木")["avoidance"] == "土木"
    assert extract_slots("不要机械")["avoidance"] == "机械"


def test_region_prefers_target_destination_over_province():
    slots = extract_slots("北京考生，想去上海就业")

    assert slots["province"] == "北京"
    assert slots["region"] == "上海"


def test_destination_does_not_fill_province_or_make_analysis_ready():
    slots = extract_slots("580分，想去上海就业")

    assert "province" not in slots
    assert slots["region"] == "上海"
    assert ready_for_analysis(slots) is False


def test_exam_origin_context_fills_province():
    slots = extract_slots("北京考生，580分，想就业")

    assert slots["province"] == "北京"
    assert "region" not in slots


def test_region_skips_negated_destination_and_uses_later_positive_destination():
    slots = extract_slots("北京考生，不想去上海，想在北京就业")

    assert slots["province"] == "北京"
    assert slots["region"] == "北京"
    assert slots.get("avoidance") == "上海"


def test_plain_negated_destination_is_avoidance_not_province():
    slots = extract_slots("580分，不去上海，想在北京就业")

    assert slots.get("avoidance") == "上海"
    assert slots["region"] == "北京"
    assert "province" not in slots


def test_region_fallback_skips_negated_only_destination():
    slots = extract_slots("湖北考生，不想去上海，想就业")

    assert slots["province"] == "湖北"
    assert slots["avoidance"] == "上海"
    assert "region" not in slots


def test_suffix_avoidance_does_not_become_positive_interest():
    slots = extract_slots("计算机不要，电气也可以，想就业")

    assert slots["avoidance"] == "计算机"
    assert slots["interest"] == "电气"


def test_region_not_filled_from_exam_origin_or_generic_occurrence():
    slots = extract_slots("北京考生，580分，想就业")

    assert slots["province"] == "北京"
    assert "region" not in slots

    slots = extract_slots("省内排名58000，想就业")

    assert "region" not in slots


def test_merge_slots_preserves_existing_when_update_empty_or_none():
    existing = {"province": "湖北", "score": 580}

    assert merge_slots(existing, {"province": "", "score": None}) == existing


def test_merge_slots_non_empty_update_overwrites_existing():
    existing = {"province": "湖北", "goal": "就业"}

    assert merge_slots(existing, {"goal": "考研", "rank": 28000}) == {
        "province": "湖北",
        "goal": "考研",
        "rank": 28000,
    }


def test_extracts_additional_subject_combinations():
    assert extract_slots("物生地580分，想就业")["subject"] == "物生地"
    assert extract_slots("物生政580分，想就业")["subject"] == "物生政"
    assert extract_slots("物政地580分，想就业")["subject"] == "物政地"
