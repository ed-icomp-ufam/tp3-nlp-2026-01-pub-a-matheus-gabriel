from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


INTERNAL_TERMS = ("mcp", "chunk", "corpus", "get_chunk", "corpus_query")
EMPTY_EXAMPLE = re.compile(
    r"Exemplo:\s*(?:N/A|\(N/A\)|não há exemplo|nao ha exemplo|não foi fornecido)",
    re.IGNORECASE,
)
SOURCE_LINE = re.compile(r"^\[S\d+\]\s+\S+", re.MULTILINE)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check tutor-explica answer quality in appendix_a_runs.jsonl.")
    parser.add_argument("runs_jsonl", type=Path)
    args = parser.parse_args()

    records = load_records(args.runs_jsonl)
    failures: list[str] = []
    warnings: list[str] = []
    for record in records:
        if record.get("skill") != "tutor-explica":
            continue
        item_id = record.get("item_id")
        answer = str(record.get("answer", ""))
        refused = "Não encontrei evidência suficiente" in answer
        lowered = answer.lower()
        source_list_only = answer.startswith("Fontes da resposta anterior:")

        for term in INTERNAL_TERMS:
            if term in lowered:
                failures.append(f"item {item_id}: termo interno exposto: {term}")

        if EMPTY_EXAMPLE.search(answer):
            failures.append(f"item {item_id}: exemplo vazio ou placeholder")

        if source_list_only:
            if not SOURCE_LINE.search(answer):
                failures.append(f"item {item_id}: lista de fontes anteriores sem linhas [Sx] URL")
            if "sustenta:" not in answer:
                failures.append(f"item {item_id}: lista de fontes anteriores sem indicação do que sustenta")
            continue

        if not refused:
            for title in ("Resposta curta:", "Explicação:", "Fontes:"):
                if title not in answer:
                    failures.append(f"item {item_id}: seção obrigatória ausente: {title}")
            if not re.search(r"\[S\d+\]", answer):
                failures.append(f"item {item_id}: resposta sem citação [Sx]")
            if "Fontes:" in answer:
                source_section = answer.split("Fontes:", 1)[1]
                if not SOURCE_LINE.search(source_section):
                    failures.append(f"item {item_id}: seção Fontes sem linhas [Sx] URL")
                if "sustenta:" not in source_section:
                    warnings.append(f"item {item_id}: fonte sem nota do que sustenta")

        if item_id == 5 and "sempre" in lowered:
            if "não é possível afirmar" not in lowered and "nao e possivel afirmar" not in lowered:
                failures.append("item 5: não nega explicitamente a afirmação absoluta")

        if item_id == 8 and not refused:
            before_sources = answer.split("Fontes:", 1)[0]
            sentence_count = len([part for part in SENTENCE_SPLIT.split(before_sources.strip()) if part.strip()])
            if sentence_count > 5:
                failures.append(f"item 8: síntese passou de cinco frases ({sentence_count})")

    print(json.dumps({"failures": failures, "warnings": warnings}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


def load_records(path: Path) -> list[dict[str, Any]]:
    records = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return records


if __name__ == "__main__":
    raise SystemExit(main())
