from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.intent import deterministic_intent


TOPICS = {
    "topics": [
        {"topic_id": "ciclo-hidrologico", "name": "Ciclo Hidrologico"},
        {"topic_id": "precipitacao", "name": "Precipitacao"},
        {"topic_id": "bacias-hidrograficas", "name": "Bacias Hidrograficas"},
    ]
}

def _load_cases() -> list[dict[str, Any]]:
    path = ROOT / "evaluation" / "fixtures" / "routing_cases.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _context_for(case: dict[str, Any]) -> dict[str, Any]:
    if not case.get("pending_review"):
        return {}
    return {
        "pending_review": {
            "topic": case.get("pending_topic", "ciclo-hidrologico"),
            "question": case.get("pending_question", "Explique o ciclo hidrologico."),
        }
    }


@pytest.mark.parametrize("case", _load_cases(), ids=lambda case: case["name"])
def test_deterministic_intent_routing_contract(case: dict[str, Any]) -> None:
    context = _context_for(case)
    result = deterministic_intent(case["input"], TOPICS, context)

    assert result["skill"] == case["expected_skill"], result
    assert result["intent"] == case["expected_intent"], result
    assert result["pending_review_action"] == case["expected_pending_review_action"], result
    if "expected_topic_hint" in case:
        assert result["topic_hint"] == case["expected_topic_hint"], result
