"""Argon-LEX Orchestrator: Independent Subtask 2 Transcription -> Genome -> MDF pipeline."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import List, Optional, Tuple

from shared.schemas.genome_schema import DictionaryGenome, MDFDocument, MDFValidationReport
from src.dictionary_genome.genome_builder import induce_dictionary_genome
from src.mdf.validator import validate_mdf
from src.parsing.grammar_aware_parser import parse_transcription_to_mdf


def run_lex_pipeline(
    transcription_text: str,
    dictionary_id: str = "dict",
    intro_text: str = "",
    genome: Optional[DictionaryGenome] = None,
    use_genome: bool = True,
    languages: Optional[List[str]] = None,
    scripts: Optional[List[str]] = None,
    gloss_language_marker: str = "ge",
) -> Tuple[MDFDocument, DictionaryGenome, MDFValidationReport, float, float]:
    """Run independent Argon-LEX pipeline from transcription text to validated MDF."""
    t0 = time.perf_counter()
    tracemalloc.start()

    active_genome = genome
    if active_genome is None:
        active_genome = induce_dictionary_genome(
            dictionary_id=dictionary_id,
            transcription_text=transcription_text,
            intro_text=intro_text,
            languages=languages,
            scripts=scripts,
            gloss_language_marker=gloss_language_marker,
        )

    mdf_doc = parse_transcription_to_mdf(
        transcription_text=transcription_text,
        dictionary_id=dictionary_id,
        genome=active_genome,
        use_genome=use_genome,
    )
    validation = validate_mdf(mdf_doc.raw_mdf)

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed = round(time.perf_counter() - t0, 4)
    return mdf_doc, active_genome, validation, elapsed, round(peak_bytes / (1024 * 1024), 3)
