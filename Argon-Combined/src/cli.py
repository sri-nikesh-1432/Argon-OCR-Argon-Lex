"""Unified CLI for ARGON-COMBINED."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console

_COMB_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _COMB_ROOT.parent
for _p in (str(_REPO_ROOT), str(_COMB_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.combined_evaluator import evaluate_combined  # noqa: E402
from src.adapters.lex_adapter import validate_mdf_text  # noqa: E402
from src.adapters.ocr_adapter import inspect_document  # noqa: E402
from src.orchestration.combined_orchestrator import run_combined_pipeline  # noqa: E402

app = typer.Typer(name="argon", help="ARGON: Collaborative Dictionary Digitization CLI (SIGTYP 2027).", no_args_is_help=True)
console = Console()


@app.command("inspect")
def cmd_inspect(pdf_path: Path = typer.Argument(..., exists=True)) -> None:
    rep = inspect_document(pdf_path)
    console.print_json(rep.model_dump_json(indent=2))


@app.command("run")
def cmd_run(
    input_pdf: Path = typer.Option(..., "--input", "-i", exists=True),
    introduction: Optional[Path] = typer.Option(None, "--introduction", exists=True),
    output_dir: Path = typer.Option(Path("outputs/argon_combined"), "--output", "-o"),
    dictionary_id: Optional[str] = typer.Option(None, "--dictionary"),
    gloss_marker: str = typer.Option("ge", "--gloss-marker"),
    intro_pages: Optional[List[int]] = typer.Option(None, "--intro-page"),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    res = run_combined_pipeline(
        pdf_path=input_pdf,
        dictionary_id=dictionary_id,
        intro_pdf_path=introduction,
        intro_pages=intro_pages,
        render_dir=output_dir / "rendered",
        gloss_language_marker=gloss_marker,
    )
    (output_dir / f"{res.dictionary_id}.txt").write_text(res.transcription.full_text, encoding="utf-8")
    (output_dir / f"{res.dictionary_id}.mdf").write_text(res.mdf_document.raw_mdf, encoding="utf-8")
    (output_dir / f"{res.dictionary_id}.genome.json").write_text(res.genome.model_dump_json(indent=2), encoding="utf-8")
    (output_dir / f"{res.dictionary_id}.provenance.json").write_text(
        json.dumps([p.model_dump() for p in res.provenance_links], indent=2), encoding="utf-8"
    )
    console.print(
        f"[green]ARGON-COMBINED complete:[/green] entries={res.validation.num_entries}, "
        f"valid={res.validation.valid}, provenance_links={len(res.provenance_links)}, "
        f"time={res.total_runtime_seconds}s"
    )


@app.command("validate")
def cmd_validate(mdf_path: Path = typer.Option(..., "--input", "-i", exists=True)) -> None:
    rep = validate_mdf_text(mdf_path.read_text(encoding="utf-8"))
    console.print_json(rep.model_dump_json(indent=2))
    if not rep.valid:
        raise typer.Exit(code=1)


@app.command("evaluate")
def cmd_evaluate(
    gold_trans: Path = typer.Option(..., "--gold-trans", exists=True),
    pred_trans: Path = typer.Option(..., "--pred-trans", exists=True),
    gold_mdf: Path = typer.Option(..., "--gold-mdf", exists=True),
    pred_mdf: Path = typer.Option(..., "--pred-mdf", exists=True),
) -> None:
    res = evaluate_combined(
        gold_trans.read_text(encoding="utf-8"),
        pred_trans.read_text(encoding="utf-8"),
        gold_mdf.read_text(encoding="utf-8"),
        pred_mdf.read_text(encoding="utf-8"),
    )
    console.print_json(res.model_dump_json(indent=2))


if __name__ == "__main__":
    app()
