from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
COMPARISON_DIR = ROOT / "evaluation" / "model_comparison"
FOCUS_ITEMS = {5, 9, 10}


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera resumo comparativo a partir dos reports por modelo.")
    parser.add_argument("--input-dir", type=Path, default=COMPARISON_DIR)
    parser.add_argument("--summary-md", type=Path, default=COMPARISON_DIR / "model_comparison_summary.md")
    parser.add_argument("--summary-json", type=Path, default=COMPARISON_DIR / "model_comparison_summary.json")
    args = parser.parse_args()

    reports = load_reports(args.input_dir)
    if len(reports) < 2:
        raise SystemExit("Esperado pelo menos dois reports em subpastas de evaluation/model_comparison/.")

    summary = build_summary(reports)
    args.summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    args.summary_md.write_text(to_markdown(summary), encoding="utf-8")
    print(f"summary={args.summary_md} json={args.summary_json}")
    return 0


def load_reports(input_dir: Path) -> list[dict[str, Any]]:
    reports = []
    for path in sorted(input_dir.glob("*/appendix_a_report.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["_comparison_slug"] = path.parent.name
        data["_comparison_path"] = _display_path(path)
        reports.append(data)
    return reports


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def build_summary(reports: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [model_row(report) for report in reports]
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "suite": "Comparação entre modelos base - Suíte Estrutural Apêndice A",
        "models": rows,
        "item_matrix": item_matrix(reports),
        "focus_items": focus_items(reports),
        "notes": [
            "Comparar qualidade semântica manualmente nos itens com manual_review_required=true.",
            "Itens 5, 9 e 10 devem ser revisados no relatório por cobrirem afirmação absoluta, tópico absurdo e recusa fora de escopo.",
        ],
    }


def model_row(report: dict[str, Any]) -> dict[str, Any]:
    citation = report.get("citation_audit", {}).get("summary", {})
    tool = report.get("tool_audit", {}).get("summary", {})
    return {
        "slug": report["_comparison_slug"],
        "report_path": report["_comparison_path"],
        "model": report.get("llm_config", {}).get("model", ""),
        "provider": report.get("llm_config", {}).get("provider", ""),
        "temperature": report.get("llm_config", {}).get("temperature"),
        "items_executed": report.get("items_executed"),
        "same_session": report.get("same_session"),
        "auto_passed_count": report.get("auto_passed_count"),
        "auto_failed_count": report.get("auto_failed_count"),
        "manual_review_count": report.get("manual_review_count"),
        "invalid_citation_count": citation.get("invalid_citation_count"),
        "all_citations_valid": citation.get("all_citations_valid"),
        "tools_used": tool.get("tools_used", []),
        "all_tools_allowed": tool.get("all_tools_allowed"),
        "failed_tool_call_count": tool.get("failed_tool_call_count"),
    }


def item_matrix(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for report in reports:
        model = report.get("llm_config", {}).get("model", report["_comparison_slug"])
        for case in report.get("cases", []):
            rows.append(
                {
                    "model": model,
                    "item_id": case.get("item_id"),
                    "name": case.get("name"),
                    "passed": case.get("passed"),
                    "failure_count": len(case.get("failures", [])),
                    "warning_count": len(case.get("warnings", [])),
                    "manual_review_required": case.get("manual_review_required"),
                    "intent_source": case.get("intent_source"),
                    "error_count": len(case.get("errors", [])),
                    "citations_used": len(case.get("sources_cited_in_answer", [])),
                }
            )
    return rows


def focus_items(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for report in reports:
        model = report.get("llm_config", {}).get("model", report["_comparison_slug"])
        for case in report.get("cases", []):
            if int(case.get("item_id", 0)) not in FOCUS_ITEMS:
                continue
            rows.append(
                {
                    "model": model,
                    "item_id": case.get("item_id"),
                    "name": case.get("name"),
                    "passed": case.get("passed"),
                    "failures": case.get("failures", []),
                    "warnings": case.get("warnings", []),
                    "answer_excerpt": str(case.get("answer", ""))[:700],
                }
            )
    return rows


def to_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# Comparação Entre Modelos Base",
        "",
        f"Gerado em: `{summary['generated_at']}`",
        "",
        "## Resumo Por Modelo",
        "",
        "| Modelo | Provider | Itens | Passou | Falhou | Citações inválidas | Tools permitidas | Revisão manual |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |",
    ]
    for model in summary["models"]:
        lines.append(
            "| {model} | {provider} | {items} | {passed} | {failed} | {invalid} | {tools_ok} | {manual} |".format(
                model=model["model"],
                provider=model["provider"],
                items=model["items_executed"],
                passed=model["auto_passed_count"],
                failed=model["auto_failed_count"],
                invalid=model["invalid_citation_count"],
                tools_ok=model["all_tools_allowed"],
                manual=model["manual_review_count"],
            )
        )
    lines.extend(
        [
            "",
            "## Matriz Por Item",
            "",
            "| Modelo | Item | Passou | Falhas | Avisos | Erros | Revisão manual |",
            "| --- | ---: | --- | ---: | ---: | ---: | --- |",
        ]
    )
    for row in summary["item_matrix"]:
        lines.append(
            f"| {row['model']} | {row['item_id']} | {row['passed']} | {row['failure_count']} | "
            f"{row['warning_count']} | {row['error_count']} | {row['manual_review_required']} |"
        )
    lines.extend(["", "## Itens 5, 9 E 10", ""])
    for row in summary["focus_items"]:
        lines.extend(
            [
                f"### {row['model']} - Item {row['item_id']}: {row['name']}",
                "",
                f"Passou: `{row['passed']}`",
                "",
                f"Falhas: `{json.dumps(row['failures'], ensure_ascii=False)}`",
                "",
                f"Avisos: `{json.dumps(row['warnings'], ensure_ascii=False)}`",
                "",
                "Trecho da resposta:",
                "",
                "```text",
                row["answer_excerpt"],
                "```",
                "",
            ]
        )
    lines.extend(["## Observações", ""])
    lines.extend(f"- {note}" for note in summary["notes"])
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
