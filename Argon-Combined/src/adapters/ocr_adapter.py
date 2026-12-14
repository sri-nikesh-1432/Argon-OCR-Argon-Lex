"""Stable adapter calling the independent Argon-OCR system."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from shared.schemas.document_schema import DocumentInspection, ReadingOrderMode
from shared.schemas.transcription_schema import DocumentTranscription, Subtask1Metrics
from shared.utilities.subproject_loader import subproject_context

_OCR_DIR = Path(__file__).resolve().parents[3] / "Argon-OCR"


def inspect_document(
    pdf_path: str | Path,
    render_dir: Optional[str | Path] = None,
    render_native_previews: bool = False,
    intro_page_numbers: Optional[List[int]] = None,
) -> DocumentInspection:
    with subproject_context(_OCR_DIR):
        from src.ingestion.pdf_loader import inspect_pdf

        return inspect_pdf(
            pdf_path=pdf_path,
            render_dir=render_dir,
            render_native_previews=render_native_previews,
            intro_page_numbers=intro_page_numbers,
        )


def run_ocr(
    pdf_path: str | Path,
    render_dir: Optional[str | Path] = None,
    reading_order_mode: ReadingOrderMode | str = "auto",
    ocr_backend: str = "auto",
    languages: Optional[List[str]] = None,
    intro_pages: Optional[List[int]] = None,
    include_intro_in_output: bool = False,
) -> DocumentTranscription:
    with subproject_context(_OCR_DIR):
        from src.pipeline.ocr_orchestrator import transcribe_pdf

        return transcribe_pdf(
            pdf_path=pdf_path,
            render_dir=render_dir,
            reading_order_mode=reading_order_mode,
            ocr_backend=ocr_backend,
            languages=languages,
            intro_pages=intro_pages,
            include_intro_in_output=include_intro_in_output,
        )


def evaluate_ocr(gold_text: str, pred_text: str) -> Subtask1Metrics:
    with subproject_context(_OCR_DIR):
        from evaluation.official_evaluator import evaluate_subtask1

        return evaluate_subtask1(gold_text, pred_text)
