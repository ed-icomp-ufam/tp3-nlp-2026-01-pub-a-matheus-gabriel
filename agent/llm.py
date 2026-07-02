"""OpenAI-compatible client configuration."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


DEFAULT_TEMPERATURE = 0
PROVIDER_ENV = {
    "lmstudio": ("LMSTUDIO_BASE_URL", "LMSTUDIO_API_KEY", "LMSTUDIO_MODEL"),
    "nvidia": ("NVIDIA_BASE_URL", "NVIDIA_API_KEY", "NVIDIA_MODEL"),
}


def _load_env() -> None:
    load_dotenv(override=False)


def _provider() -> str:
    provider = os.getenv("LLM_PROVIDER", "lmstudio").strip().lower()
    if provider not in PROVIDER_ENV:
        options = ", ".join(PROVIDER_ENV)
        raise RuntimeError(f"LLM_PROVIDER inválido: {provider!r}. Use um destes: {options}.")
    return provider


def get_llm_config() -> dict[str, str | int]:
    """Return non-secret model configuration for logs and diagnostics."""
    _load_env()
    provider = _provider()
    base_url_env, api_key_env, model_env = PROVIDER_ENV[provider]
    return {
        "provider": provider,
        "base_url": os.getenv(base_url_env, ""),
        "api_key": "***" if os.getenv(api_key_env) else "",
        "model": os.getenv(model_env, ""),
        "temperature": DEFAULT_TEMPERATURE,
    }


def build_chat_model() -> ChatOpenAI:
    """Build a deterministic ChatOpenAI client."""
    _load_env()
    provider = _provider()
    base_url_env, api_key_env, model_env = PROVIDER_ENV[provider]
    missing = [name for name in PROVIDER_ENV[provider] if not os.getenv(name)]
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(
            f"Configuração do provedor {provider!r} ausente. Defina as variáveis: "
            f"{joined}. Veja .env.example."
        )
    return ChatOpenAI(
        base_url=os.environ[base_url_env],
        api_key=os.environ[api_key_env],
        model=os.environ[model_env],
        temperature=DEFAULT_TEMPERATURE,
    )
