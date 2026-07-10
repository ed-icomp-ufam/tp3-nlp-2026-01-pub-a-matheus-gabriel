from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "evaluation" / "model_comparison"
DEFAULT_MODELS = ("qwen2.5-7b-instruct-mlx", "google/gemma-4-e4b")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Roda a Suíte Estrutural em paths separados para comparar modelos base."
    )
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS), help="Modelos a comparar.")
    parser.add_argument("--provider", default="lmstudio", help="Provider configurado em agent/llm.py.")
    parser.add_argument("--base-url", default="http://localhost:1234/v1", help="Base URL OpenAI-compatible.")
    parser.add_argument("--api-key", default="lm-studio", help="API key do provider.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_ROOT, help="Diretório raiz dos resultados.")
    parser.add_argument("--python", default=sys.executable, help="Interpretador Python usado para rodar a suíte.")
    parser.add_argument(
        "--keep-existing",
        action="store_true",
        help="Não limpa a subpasta do modelo antes da execução.",
    )
    args = parser.parse_args()

    for model in args.models:
        model_dir = args.output_dir / slugify(model)
        if model_dir.exists() and not args.keep_existing:
            shutil.rmtree(model_dir)
        model_dir.mkdir(parents=True, exist_ok=True)
        run_suite(
            python=args.python,
            provider=args.provider,
            base_url=args.base_url,
            api_key=args.api_key,
            model=model,
            model_dir=model_dir,
        )
    return 0


def run_suite(
    *,
    python: str,
    provider: str,
    base_url: str,
    api_key: str,
    model: str,
    model_dir: Path,
) -> None:
    env = os.environ.copy()
    env.update(
        {
            "TUTOR_USE_LLM": "1",
            "TUTOR_USE_INTENT_LLM": "1",
            "LLM_PROVIDER": provider,
            "APPENDIX_A_RUNS_PATH": _suite_output_path(model_dir / "appendix_a_runs.jsonl"),
            "APPENDIX_A_REPORT_PATH": _suite_output_path(model_dir / "appendix_a_report.json"),
            "APPENDIX_A_MARKDOWN_REPORT": _suite_output_path(model_dir / "appendix_a_report.md"),
            "APPENDIX_A_TUTOR_LOG_PATH": _suite_output_path(model_dir / "appendix_a_tutor_runs.jsonl"),
            "APPENDIX_A_CITATION_AUDIT_PATH": _suite_output_path(model_dir / "appendix_a_citation_audit.json"),
            "APPENDIX_A_TOOL_AUDIT_PATH": _suite_output_path(model_dir / "appendix_a_tool_audit.json"),
        }
    )
    provider_upper = provider.upper()
    env[f"{provider_upper}_BASE_URL"] = base_url
    env[f"{provider_upper}_API_KEY"] = api_key
    env[f"{provider_upper}_MODEL"] = model

    subprocess.run(
        [python, "evaluation/structural/appendix_a_suite.py"],
        cwd=ROOT,
        env=env,
        check=True,
    )


def slugify(model: str) -> str:
    return (
        model.strip()
        .replace("/", "-")
        .replace(":", "-")
        .replace(" ", "-")
        .lower()
    )


def _suite_output_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
