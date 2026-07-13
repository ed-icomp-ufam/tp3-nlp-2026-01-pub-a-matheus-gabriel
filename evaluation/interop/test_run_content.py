from __future__ import annotations

import asyncio
import csv
import json
from pathlib import Path
from typing import Any

import pytest

from evaluation.interop.run_content import (
    CatalogValidationError,
    extract_objective_answer,
    load_question_catalog,
    run_content_suite,
    validate_question_texts,
)


class FakeClient:
    def __init__(self) -> None:
        self.active_server = "b_p7_gladson"


class FakeLoop:
    def __init__(self, *, fail_on: int | None = None, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.fail_on = fail_on
        self.client = FakeClient()
        self.session_id = "content-session"
        self.prompts: list[str] = []
        self.last_state: dict[str, Any] = {}

    async def setup(self) -> None:
        return None

    async def handle(self, prompt: str) -> str:
        self.prompts.append(prompt)
        index = len(self.prompts)
        if self.fail_on == index:
            raise RuntimeError(f"question {index} failed")
        question_id = f"q{index:02d}"
        self.last_state = {
            "skill": "tutor-simulado",
            "session_id": self.session_id,
            "active_server": "b_p7_gladson",
            "discipline": "Contabilidade I",
            "corpus_hash": "hash-bp7",
            "topics": {"area": "Ciências Contábeis", "corpus_hash": "hash-bp7"},
            "citations": [{"source_id": "S1", "chunk_id": f"chunk-{index}", "source_url": "https://example.org"}],
            "chunks": [{"chunk_id": f"chunk-{index}"}],
            "selected_evidence": [{"chunk_id": f"chunk-{index}"}],
            "tool_calls": [
                {"tool": "list_topics", "args": {}, "ok": True, "latency_ms": 1},
                {"tool": "corpus_query", "args": {"query": prompt, "k": 5, "filters": None}, "ok": True, "latency_ms": 2},
                {"tool": "get_chunk", "args": {"chunk_id": f"chunk-{index}"}, "ok": True, "latency_ms": 3},
            ],
        }
        if "discursiva" in prompt:
            return "Resposta: resposta discursiva integral preservada. [S1]\n\nFontes:\n[S1] https://example.org"
        return "Alternativa: A\n\nJustificativa curta: sustentada pela fonte. [S1]\n\nFontes:\n[S1] https://example.org"


def _factory(captured: list[FakeLoop], **options: Any):
    def build(**kwargs: Any) -> FakeLoop:
        loop = FakeLoop(**kwargs, **options)
        captured.append(loop)
        return loop

    return build


def _write_catalog(path: Path, rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "question_id",
        "enade_year",
        "question_number",
        "question_type",
        "official_url",
        "official_answer",
        "official_answer_reference",
        "topic",
        "included",
        "notes",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _rows(count: int = 20) -> list[dict[str, str]]:
    rows = []
    for index in range(1, count + 1):
        discursive = index == count
        rows.append(
            {
                "question_id": f"q{index:02d}",
                "enade_year": "2022",
                "question_number": str(index),
                "question_type": "discursive" if discursive else "multiple_choice",
                "official_url": f"https://example.org/enade/{index}",
                "official_answer": "" if discursive else "A",
                "official_answer_reference": "padrao oficial" if discursive else "",
                "topic": "contabilidade",
                "included": "true",
                "notes": "",
            }
        )
    return rows


def _write_texts(path: Path, rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    texts = {
        row["question_id"]: (
            "Questão discursiva: explique o tratamento contábil solicitado."
            if row["question_type"] == "discursive"
            else "Questão objetiva: assinale a correta. a) correta b) incorreta"
        )
        for row in rows
    }
    path.write_text(json.dumps(texts), encoding="utf-8")
    return path


def test_catalog_validation_accepts_twenty_to_thirty_questions(tmp_path: Path) -> None:
    questions = load_question_catalog(_write_catalog(tmp_path / "questions.csv", _rows(20)))

    assert len(questions) == 20


def test_catalog_validation_rejects_quantity_outside_range(tmp_path: Path) -> None:
    with pytest.raises(CatalogValidationError, match="entre 20 e 30"):
        load_question_catalog(_write_catalog(tmp_path / "questions.csv", _rows(19)))


def test_catalog_validation_rejects_duplicate_ids(tmp_path: Path) -> None:
    rows = _rows(20)
    rows[1]["question_id"] = rows[0]["question_id"]

    with pytest.raises(CatalogValidationError, match="duplicado"):
        load_question_catalog(_write_catalog(tmp_path / "questions.csv", rows))


def test_catalog_validation_requires_objective_answer(tmp_path: Path) -> None:
    rows = _rows(20)
    rows[0]["official_answer"] = ""

    with pytest.raises(CatalogValidationError, match="sem official_answer"):
        load_question_catalog(_write_catalog(tmp_path / "questions.csv", rows))


def test_catalog_validation_requires_discursive_reference(tmp_path: Path) -> None:
    rows = _rows(20)
    rows[-1]["official_answer_reference"] = ""

    with pytest.raises(CatalogValidationError, match="sem official_answer_reference"):
        load_question_catalog(_write_catalog(tmp_path / "questions.csv", rows))


def test_question_text_validation_requires_local_text(tmp_path: Path) -> None:
    questions = load_question_catalog(_write_catalog(tmp_path / "questions.csv", _rows(20)))

    with pytest.raises(CatalogValidationError, match="sem texto local"):
        validate_question_texts(questions, {"q01": "texto"})


def test_extract_objective_answer() -> None:
    assert extract_objective_answer("Alternativa: C\n\nJustificativa curta: x") == ("C", "")
    assert extract_objective_answer("Alternativa: indeterminada") == ("INDETERMINADA", "")
    assert extract_objective_answer("sem alternativa")[0] == ""
    assert "ambigua" in extract_objective_answer("Alternativa: A\nAlternativa: B")[1]


def test_content_runner_generates_artifacts_and_uses_simulado_session_isolation(tmp_path: Path) -> None:
    rows = _rows(20)
    questions = _write_catalog(tmp_path / "questions.csv", rows)
    texts = _write_texts(tmp_path / "local" / "question_texts.json", rows)
    output = tmp_path / "results"
    captured: list[FakeLoop] = []

    run = asyncio.run(
        run_content_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_content",
            questions_path=questions,
            question_texts_path=texts,
            output=output,
            memory_path=tmp_path / "content_memory.sqlite",
            log_path=tmp_path / "content_tutor.jsonl",
            loop_factory=_factory(captured),
        )
    )

    assert captured[0].kwargs["student_id"] == "interop_b_p7_content"
    assert captured[0].kwargs["memory_path"] == tmp_path / "content_memory.sqlite"
    assert run["same_session"] is True
    assert run["technical_success_count"] == 20
    assert all("tutor-simulado" in prompt for prompt in captured[0].prompts)
    assert "official_answer" not in captured[0].prompts[0]
    for name in (
        "run.json",
        "responses.jsonl",
        "mcp_calls.jsonl",
        "objective_scores.csv",
        "discursive_evaluation_template.csv",
        "citation_evaluation_template.csv",
        "summary.md",
    ):
        assert (output / name).exists()

    responses = [json.loads(line) for line in (output / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [row["question_id"] for row in responses] == [row["question_id"] for row in rows]
    assert responses[-1]["discursive_answer"] == "resposta discursiva integral preservada. [S1]"

    score_rows = list(csv.DictReader((output / "objective_scores.csv").open(encoding="utf-8")))
    assert score_rows[0]["predicted_answer"] == "A"
    assert score_rows[0]["correct"] == "True"

    disc_rows = list(csv.DictReader((output / "discursive_evaluation_template.csv").open(encoding="utf-8")))
    assert disc_rows == [
        {
            "question_id": "q20",
            "evaluator": "",
            "utility": "",
            "coherence": "",
            "answer_fidelity": "",
            "tone_adequacy": "",
            "notes": "",
        }
    ]

    citation_rows = list(csv.DictReader((output / "citation_evaluation_template.csv").open(encoding="utf-8")))
    assert len(citation_rows) == 20
    assert all(row["evaluator"] == "" and row["justification"] == "" for row in citation_rows)


def test_content_runner_preserves_partial_results_on_error(tmp_path: Path) -> None:
    rows = _rows(20)
    questions = _write_catalog(tmp_path / "questions.csv", rows)
    texts = _write_texts(tmp_path / "local" / "question_texts.json", rows)
    output = tmp_path / "results"

    run = asyncio.run(
        run_content_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_content",
            questions_path=questions,
            question_texts_path=texts,
            output=output,
            memory_path=tmp_path / "content_memory.sqlite",
            log_path=tmp_path / "content_tutor.jsonl",
            loop_factory=_factory([], fail_on=3),
        )
    )

    assert run["questions_executed"] == 3
    assert run["technical_success_count"] == 2
    assert run["technical_error_questions"] == ["q03"]
    responses = [json.loads(line) for line in (output / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    assert responses[-1]["question_id"] == "q03"
    assert responses[-1]["success"] is False
