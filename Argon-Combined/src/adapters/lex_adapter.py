"""Stable adapter calling the independent Argon-LEX system."""

from __future__ import annotations

from typing import List, Optional, Tuple

from shared.schemas.genome_schema import (
    DictionaryGenome,
    MDFDocument,
    MDFValidationReport,
    RuleStatus,
    Subtask2Metrics,
)
from shared.utilities.subproject_loader import subproject_context

_LEX_DIR = Path = __import__("pathlib").Path(__file__).resolve().parents[3] / "Argon-LEX"


def run_lex(
    transcription_text: str,
    dictionary_id: str = "dict",
    intro_text: str = "",
    genome: Optional[DictionaryGenome] = None,
    use_genome: bool = True,
    languages: Optional[List[str]] = None,
    scripts: Optional[List[str]] = None,
    gloss_language_marker: str = "ge",
) -> Tuple[MDFDocument, DictionaryGenome, MDFValidationReport, float, float]:
    with subproject_context(_LEX_DIR):
        from src.pipeline.lex_orchestrator import run_lex_pipeline

        return run_lex_pipeline(
            transcription_text=transcription_text,
            dictionary_id=dictionary_id,
            intro_text=intro_text,
            genome=genome,
            use_genome=use_genome,
            languages=languages,
            scripts=scripts,
            gloss_language_marker=gloss_language_marker,
        )


def run_lex_baseline_e4(transcription_text: str, dictionary_id: str = "e4_baseline") -> MDFDocument:
    with subproject_context(_LEX_DIR):
        from src.parsing.sequence_labeler import SequenceLabelingBaseline

        return SequenceLabelingBaseline().parse(transcription_text, dictionary_id=dictionary_id)


def update_genome_rule(
    genome: DictionaryGenome,
    rule_id: str,
    new_status: RuleStatus,
    note: Optional[str] = None,
) -> DictionaryGenome:
    with subproject_context(_LEX_DIR):
        from src.dictionary_genome.genome_builder import update_rule_status

        return update_rule_status(genome, rule_id, new_status, note=note)


def validate_mdf_text(mdf_text: str) -> MDFValidationReport:
    with subproject_context(_LEX_DIR):
        from src.mdf.validator import validate_mdf

        return validate_mdf(mdf_text)


def evaluate_lex(gold_mdf: str, pred_mdf: str) -> Subtask2Metrics:
    with subproject_context(_LEX_DIR):
        from evaluation.official_evaluator import evaluate_subtask2

        return evaluate_subtask2(gold_mdf, pred_mdf)
