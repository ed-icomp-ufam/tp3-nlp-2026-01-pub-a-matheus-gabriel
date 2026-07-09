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

REQUIRED_FIELDS = {
    "input",
    "pending_review",
    "expected_skill",
    "expected_intent",
    "expected_pending_review_action",
    "expected_topic_hint",
    "notes",
}


def _load_cases() -> list[dict[str, Any]]:
    path = ROOT / "evaluation" / "fixtures" / "routing_cases.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    assert len(cases) >= 40
    for case in cases:
        missing = REQUIRED_FIELDS - set(case)
        assert not missing, f"{case.get('name', case.get('input'))}: campos ausentes {sorted(missing)}"
    return cases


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
def test_deterministic_intent_routing_regression(case: dict[str, Any]) -> None:
    """Regressão unitária de roteamento: usa deterministic_intent sem LLM e não avalia a resposta final do tutor."""
    result = deterministic_intent(case["input"], TOPICS, _context_for(case))

    assert result["skill"] == case["expected_skill"], result
    assert result["intent"] == case["expected_intent"], result
    assert result["pending_review_action"] == case["expected_pending_review_action"], result
    if case["expected_topic_hint"]:
        assert result["topic_hint"] == case["expected_topic_hint"], result


def test_practice_requests_never_route_to_simulado() -> None:
    practice_cases = [case for case in _load_cases() if "prática" in case["notes"] or "quiz" in case["notes"] or "sabatina" in case["notes"]]
    assert practice_cases
    for case in practice_cases:
        result = deterministic_intent(case["input"], TOPICS, _context_for(case))
        assert result["skill"] != "tutor-simulado", result
