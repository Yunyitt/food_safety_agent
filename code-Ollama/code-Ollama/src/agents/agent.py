import os
import json
from typing import List, Tuple

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage

LLM_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", "agent_llm_config.json")

MAX_MESSAGES = 20


def load_config(config_path: str = LLM_CONFIG) -> dict:
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_llm(cfg: dict) -> ChatOpenAI:
    config_section = cfg.get("config", {})

    api_key = os.getenv("LLM_API_KEY", "ollama")
    base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
    model_name = os.getenv("LLM_MODEL", config_section.get("model", "qwen2.5:7b"))

    return ChatOpenAI(
        model=model_name,
        api_key=api_key,
        base_url=base_url,
        temperature=config_section.get("temperature", 0.4),
        max_tokens=config_section.get("max_completion_tokens", 4000),
        timeout=config_section.get("timeout", 600),
        streaming=True,
    )


def create_messages_with_system(system_prompt: str, history: List[Tuple[str, str]]) -> List[BaseMessage]:
    messages: List[BaseMessage] = [SystemMessage(content=system_prompt)]
    for role, content in history:
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


class FoodSafetyAgent:
    def __init__(self, config_path: str = LLM_CONFIG):
        self.cfg = load_config(config_path)
        self.llm = create_llm(self.cfg)
        self.system_prompt = self.cfg.get("sp", "")
        self.history: List[Tuple[str, str]] = []

    def chat(self, user_input: str) -> str:
        self.history.append(("user", user_input))

        if len(self.history) > MAX_MESSAGES * 2:
            self.history = self.history[-(MAX_MESSAGES * 2):]

        messages = create_messages_with_system(self.system_prompt, self.history)

        try:
            response = self.llm.invoke(messages)
            reply = response.content
        except Exception as e:
            reply = f"抱歉，出现了错误: {str(e)}\n请检查您的 API Key 和网络连接。"

        self.history.append(("assistant", reply))
        return reply

    def chat_stream(self, user_input: str):
        self.history.append(("user", user_input))

        if len(self.history) > MAX_MESSAGES * 2:
            self.history = self.history[-(MAX_MESSAGES * 2):]

        messages = create_messages_with_system(self.system_prompt, self.history)

        full_reply = ""
        try:
            for chunk in self.llm.stream(messages):
                if chunk.content:
                    full_reply += chunk.content
                    yield chunk.content
        except Exception as e:
            error_msg = f"\n\n[错误] {str(e)}"
            full_reply = error_msg
            yield error_msg

        self.history.append(("assistant", full_reply))

    def reset(self):
        self.history = []

    def get_history(self) -> List[Tuple[str, str]]:
        return list(self.history)


def build_agent() -> FoodSafetyAgent:
    return FoodSafetyAgent()