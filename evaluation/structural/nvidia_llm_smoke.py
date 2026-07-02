from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.llm import DEFAULT_TEMPERATURE, build_chat_model, get_llm_config


def main() -> None:
    config = get_llm_config()
    assert config["provider"] == "nvidia"
    assert config["base_url"]
    assert config["api_key"] == "***"
    assert config["model"]
    assert config["temperature"] == DEFAULT_TEMPERATURE
    assert type(build_chat_model()).__name__ == "ChatOpenAI"
    print("nvidia_llm_smoke ok", config)


if __name__ == "__main__":
    main()
