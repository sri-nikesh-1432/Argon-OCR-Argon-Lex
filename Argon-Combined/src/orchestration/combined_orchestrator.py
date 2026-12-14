"""Argon-Combined Orchestrator: calls independent Argon-OCR and Argon-LEX via adapters."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from shared.schemas.genome_schema import DictionaryGenome, MDFDocument, MDFValidationReport
from shared.schemas.provenance_schema import ProvenanceLink
from shared.schemas.transcription_schema import DocumentTranscription
from src.adapters.lex_adapter import run_lex
from src.adapters.ocr_adapter import run_ocr
from src.integration.constrained_feedback import FeedbackReport, apply_constrained_feedback
from src.integration.provenance_linker import build_provenance_links


class CombinedPipelineResult(BaseModel):
    dictionary_id: str
    transcription: DocumentTranscription
    genome: DictionaryGenome
    mdf_document: MDFDocument
    validation: MDFValidationReport
    feedback_report: FeedbackReport = Field(default_factory=FeedbackReport)
    provenance_links: List[ProvenanceLink] = Field(default_factory=list)
    total_runtime_seconds: float = 0.0
    peak_memory_mb: float = 0.0


def run_combined_pipeline(
    pdf_path: str | Path,
    dictionary_id: Optional[str] = None,
    intro_pdf_path: Optional[str | Path] = None,
    intro_pages: Optional[List[int]] = None,
    render_dir: Optional[str | Path] = None,
    reading_order_mode: str = "auto",
    ocr_backend: str = "auto",
    languages: Optional[List[str]] = None,
    gloss_language_marker: str = "ge",
    use_genome: bool = True,
    use_constrained_feedback: bool = True,
) -> CombinedPipelineResult:
    """Execute end-to-end ARGON-COMBINED pipeline without duplicating OCR or LEX algorithms."""
    t0 = time.perf_counter()
    tracemalloc.start()

    pdf = Path(pdf_path)
    dict_id = dictionary_id or pdf.stem

    # 1. Stage 1: Argon-OCR (independent Subtask 1)
    transcription = run_ocr(
        pdf_path=pdf,
        render_dir=render_dir,
        reading_order_mode=reading_order_mode,
        ocr_backend=ocr_backend,
        languages=languages,
        intro_pages=intro_pages,
        include_intro_in_output=False,
    )

    # Optional introductory PDF extraction via Argon-OCR
    intro_text = ""
    if intro_pdf_path is not None and Path(intro_pdf_path).exists():
        intro_trans = run_ocr(
            pdf_path=intro_pdf_path,
            render_dir=render_dir,
            ocr_backend=ocr_backend,
            languages=languages,
            include_intro_in_output=True,
        )
        intro_text = intro_trans.full_text
    elif intro_pages:
        intro_trans = run_ocr(
            pdf_path=pdf,
            render_dir=render_dir,
            ocr_backend=ocr_backend,
            languages=languages,
            intro_pages=None,
            include_intro_in_output=True,
        )
        intro_set = set(intro_pages)
        intro_text = "\n".join(p.plain_text for p in intro_trans.pages if p.page_number in intro_set)

    # 2. Initial Stage 2 Genome Induction & Parsing via Argon-LEX
    mdf_doc, genome, validation, _, _ = run_lex(
        transcription_text=transcription.full_text,
        dictionary_id=dict_id,
        intro_text=intro_text,
        use_genome=use_genome,
        languages=languages,
        gloss_language_marker=gloss_language_marker,
    )

    # 3. Optional Constrained Feedback (re-rank ambiguous OCR candidates using Genome)
    fb_report = FeedbackReport()
    if use_constrained_feedback and use_genome:
        transcription, fb_report = apply_constrained_feedback(transcription, genome)
        if fb_report.applied_count > 0:
            mdf_doc, genome, validation, _, _ = run_lex(
                transcription_text=transcription.full_text,
                dictionary_id=dict_id,
                intro_text=intro_text,
                genome=genome,
                use_genome=use_genome,
                languages=languages,
                gloss_language_marker=gloss_language_marker,
            )

    # 4. End-to-End Provenance Linking
    prov_links = build_provenance_links(transcription, mdf_doc)

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return CombinedPipelineResult(
        dictionary_id=dict_id,
        transcription=transcription,
        genome=genome,
        mdf_document=mdf_doc,
        validation=validation,
        feedback_report=fb_report,
        provenance_links=prov_links,
        total_runtime_seconds=round(time.perf_counter() - t0, 4),
        peak_memory_mb=round(peak_bytes / (1024 * 1024), 3),
    )
