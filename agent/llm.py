"""LM Studio/OpenAI-compatible client configuration."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


REQUIRED_ENV = ("LMSTUDIO_BASE_URL", "LMSTUDIO_API_KEY", "LMSTUDIO_MODEL")
DEFAULT_TEMPERATURE = 0


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    temperature: int = DEFAULT_TEMPERATURE

    def public_dict(self) -> dict[str, str | int]:
        data = asdict(self)
        data["api_key"] = "***"
        return data


def _load_env() -> None:
    load_dotenv(override=False)


def get_llm_config() -> dict[str, str | int]:
    """Return non-secret model configuration for logs and diagnostics."""
    _load_env()
    return LLMConfig(
        base_url=os.getenv("LMSTUDIO_BASE_URL", ""),
        api_key=os.getenv("LMSTUDIO_API_KEY", ""),
        model=os.getenv("LMSTUDIO_MODEL", ""),
    ).public_dict()


def build_chat_model() -> ChatOpenAI:
    """Build a deterministic ChatOpenAI client pointed at LM Studio."""
    _load_env()
    missing = [name for name in REQUIRED_ENV if not os.getenv(name)]
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(
            "Configuração do LM Studio ausente. Defina as variáveis: "
            f"{joined}. Veja .env.example."
        )
    return ChatOpenAI(
        base_url=os.environ["LMSTUDIO_BASE_URL"],
        api_key=os.environ["LMSTUDIO_API_KEY"],
        model=os.environ["LMSTUDIO_MODEL"],
        temperature=DEFAULT_TEMPERATURE,
    )
