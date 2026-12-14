"""Independent CLI for Argon-OCR (SIGTYP 2027 Subtask 1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.table import Table

_OCR_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _OCR_ROOT.parent
for _p in (str(_REPO_ROOT), str(_OCR_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask1  # noqa: E402
from src.ingestion.pdf_loader import inspect_pdf  # noqa: E402
from src.pipeline.ocr_orchestrator import transcribe_pdf  # noqa: E402

app = typer.Typer(name="argon-ocr", help="Argon-OCR: Subtask 1 Faithful Transcription CLI.", no_args_is_help=True)
console = Console()


@app.command("inspect")
def cmd_inspect(
    pdf_path: Path = typer.Argument(..., exists=True, readable=True),
    render_dir: Optional[Path] = typer.Option(None, "--render-dir"),
) -> None:
    report = inspect_pdf(pdf_path, render_dir=render_dir)
    table = Table(title=f"PDF Inspection: {report.document_id}")
    table.add_column("Page", justify="right")
    table.add_column("Type")
    table.add_column("Native Chars", justify="right")
    table.add_column("Images", justify="right")
    table.add_column("Size (pt)")
    for p in report.pages:
        table.add_row(str(p.page_number), p.page_type.value, str(p.native_char_count), str(p.image_count), f"{p.width:.0f}x{p.height:.0f}")
    console.print(table)


@app.command("transcribe")
def cmd_transcribe(
    pdf_path: Path = typer.Argument(..., exists=True, readable=True),
    output_dir: Path = typer.Option(Path("outputs/argon_ocr"), "--output", "-o"),
    reading_order: str = typer.Option("auto", "--reading-order"),
    backend: str = typer.Option("auto", "--backend"),
    intro_pages: Optional[List[int]] = typer.Option(None, "--intro-page"),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = transcribe_pdf(
        pdf_path=pdf_path,
        render_dir=output_dir / "rendered",
        reading_order_mode=reading_order,
        ocr_backend=backend,
        intro_pages=intro_pages,
    )
    txt_path = output_dir / f"{result.document_id}.txt"
    json_path = output_dir / f"{result.document_id}.ocr.json"
    txt_path.write_text(result.full_text, encoding="utf-8")
    json_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"[green]Transcription saved:[/green] {txt_path}")


@app.command("evaluate")
def cmd_evaluate(
    gold: Path = typer.Option(..., "--gold", exists=True),
    pred: Path = typer.Option(..., "--pred", exists=True),
    out_json: Optional[Path] = typer.Option(None, "--out-json"),
) -> None:
    m = evaluate_subtask1(gold.read_text(encoding="utf-8"), pred.read_text(encoding="utf-8"))
    console.print_json(m.model_dump_json(indent=2))
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(m.model_dump(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    app()
