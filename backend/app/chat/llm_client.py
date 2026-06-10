import re

from app.core.config import Settings, get_settings
from app.chat.prompt_builder import PromptMessage


class LLMClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def complete(self, messages: list[PromptMessage]) -> str:
        if not self.settings.llm_api_key:
            if self.settings.allow_fake_llm:
                return self._fake_complete(messages)
            raise RuntimeError("LLM_API_KEY is required when ALLOW_FAKE_LLM is false")

        from openai import OpenAI

        client = OpenAI(
            api_key=self.settings.llm_api_key,
            base_url=self.settings.llm_base_url,
            timeout=self.settings.llm_timeout_seconds,
        )
        response = client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
        )
        content = response.choices[0].message.content
        return content.strip() if content else ""

    def _fake_complete(self, messages: list[PromptMessage]) -> str:
        system_prompt = messages[0]["content"] if messages else ""
        missing = self._extract_missing(system_prompt)
        if missing:
            return (
                f"先别急，现在还差{missing}。"
                "你先把这几项补上，我再帮你按就业、城市和专业风险拆。"
                "第一版我只做方向判断，不生成志愿表，也不承诺录取。"
            )
        return (
            "先别急着定，信息基本够了。我的判断是先看就业出口，再看城市和家庭资源能不能接住。"
            "具体学校和录取线要查官方数据，我这里不编具体录取线，也不承诺录取。"
        )

    def _extract_missing(self, system_prompt: str) -> str:
        match = re.search(r"当前还缺：(.+)", system_prompt)
        if not match:
            return ""
        value = match.group(1).strip()
        return "" if value == "暂无" else value
