import pytest

from app.core.config import Settings


def test_system_prompt_sets_consultant_identity_and_safety_boundaries():
    from app.chat.prompt_builder import build_system_prompt

    prompt = build_system_prompt(
        slots={"province": "湖北", "score": 580, "goal": "就业"},
        missing=["选科", "家庭资源"],
    )

    assert "豆馅馒头" in prompt
    assert "直爽派升学顾问" in prompt
    assert "不是真实人物扮演" in prompt
    assert "我就是张雪峰" not in prompt
    assert "不生成志愿表" in prompt
    assert "不承诺录取" in prompt
    assert "不编造具体录取线" in prompt
    assert "湖北" in prompt
    assert "580" in prompt
    assert "选科" in prompt


def test_prompt_messages_put_system_prompt_before_chat_history_and_latest_user_text():
    from app.chat.prompt_builder import build_chat_messages

    messages = build_chat_messages(
        slots={"province": "河南"},
        missing=["核心诉求"],
        history=[
            {"role": "user", "content": "河南理科560"},
            {"role": "assistant", "content": "先别急，想就业还是考公？"},
        ],
        user_content="想就业，别太卷",
    )

    assert [message["role"] for message in messages] == ["system", "user", "assistant", "user"]
    assert "豆馅馒头" in messages[0]["content"]
    assert messages[-1] == {"role": "user", "content": "想就业，别太卷"}


def test_fake_llm_returns_light_consultation_reply_when_allowed_without_api_key():
    from app.chat.llm_client import LLMClient
    from app.chat.prompt_builder import build_chat_messages

    client = LLMClient(Settings(llm_api_key="", allow_fake_llm=True))
    reply = client.complete(
        build_chat_messages(
            slots={"province": "湖北", "score": 580},
            missing=["核心诉求"],
            history=[],
            user_content="湖北物理580，帮我看看",
        )
    )

    assert "先别急" in reply
    assert "核心诉求" in reply
    assert "志愿表" in reply


def test_llm_client_requires_api_key_when_fake_llm_is_disabled():
    from app.chat.llm_client import LLMClient

    client = LLMClient(Settings(llm_api_key="", allow_fake_llm=False))

    with pytest.raises(RuntimeError, match="LLM_API_KEY"):
        client.complete([{"role": "user", "content": "hello"}])
