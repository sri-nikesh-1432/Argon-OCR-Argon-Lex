"""Independent CLI for Argon-LEX (SIGTYP 2027 Subtask 2: Dictionary Parsing & Genome)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

_LEX_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _LEX_ROOT.parent
for _p in (str(_REPO_ROOT), str(_LEX_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask2  # noqa: E402
from src.dictionary_genome.genome_builder import induce_dictionary_genome, load_genome, save_genome  # noqa: E402
from src.mdf.validator import validate_mdf_file  # noqa: E402
from src.pipeline.lex_orchestrator import run_lex_pipeline  # noqa: E402

app = typer.Typer(name="argon-lex", help="Argon-LEX: Subtask 2 Dictionary Parsing & Genome CLI.", no_args_is_help=True)
console = Console()


@app.command("genome-build")
def cmd_genome_build(
    dictionary_id: str = typer.Option(..., "--dictionary"),
    transcription: Optional[Path] = typer.Option(None, "--transcription", exists=True),
    introduction: Optional[Path] = typer.Option(None, "--introduction", exists=True),
    gloss_marker: str = typer.Option("ge", "--gloss-marker"),
    output: Path = typer.Option(Path("outputs/genome.json"), "--output", "-o"),
) -> None:
    trans_txt = transcription.read_text(encoding="utf-8") if transcription else ""
    intro_txt = introduction.read_text(encoding="utf-8") if introduction else ""
    genome = induce_dictionary_genome(
        dictionary_id=dictionary_id,
        transcription_text=trans_txt,
        intro_text=intro_txt,
        gloss_language_marker=gloss_marker,
    )
    save_genome(genome, output)
    console.print(f"[green]Dictionary Genome saved:[/green] {output} ({len(genome.rules)} rules, {len(genome.abbreviations)} abbreviations)")


@app.command("parse")
def cmd_parse(
    transcription: Path = typer.Argument(..., exists=True, readable=True),
    dictionary_id: str = typer.Option("dict", "--dictionary"),
    introduction: Optional[Path] = typer.Option(None, "--introduction", exists=True),
    genome_path: Optional[Path] = typer.Option(None, "--genome", exists=True),
    gloss_marker: str = typer.Option("ge", "--gloss-marker"),
    output_dir: Path = typer.Option(Path("outputs/argon_lex"), "--output", "-o"),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    trans_txt = transcription.read_text(encoding="utf-8")
    intro_txt = introduction.read_text(encoding="utf-8") if introduction else ""
    loaded_genome = load_genome(genome_path) if genome_path else None

    mdf_doc, genome, val, elapsed, peak_mb = run_lex_pipeline(
        transcription_text=trans_txt,
        dictionary_id=dictionary_id,
        intro_text=intro_txt,
        genome=loaded_genome,
        gloss_language_marker=gloss_marker,
    )
    mdf_out = output_dir / f"{dictionary_id}.mdf"
    mdf_out.write_text(mdf_doc.raw_mdf, encoding="utf-8")
    save_genome(genome, output_dir / f"{dictionary_id}.genome.json")
    (output_dir / f"{dictionary_id}.lex.json").write_text(mdf_doc.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"[green]MDF saved:[/green] {mdf_out} (entries={val.num_entries}, valid={val.valid}, time={elapsed}s)")


@app.command("validate")
def cmd_validate(mdf_path: Path = typer.Argument(..., exists=True)) -> None:
    report, official_out = validate_mdf_file(mdf_path)
    console.print_json(report.model_dump_json(indent=2))
    if official_out:
        console.print(official_out)
    if not report.valid:
        raise typer.Exit(code=1)


@app.command("evaluate")
def cmd_evaluate(
    gold: Path = typer.Option(..., "--gold", exists=True),
    pred: Path = typer.Option(..., "--pred", exists=True),
    out_json: Optional[Path] = typer.Option(None, "--out-json"),
) -> None:
    m = evaluate_subtask2(gold.read_text(encoding="utf-8"), pred.read_text(encoding="utf-8"))
    console.print_json(m.model_dump_json(indent=2))
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(m.model_dump(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    app()
