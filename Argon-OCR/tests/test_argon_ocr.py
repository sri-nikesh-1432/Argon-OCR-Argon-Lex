"""Independent tests for Argon-OCR (Subtask 1: Faithful Transcription)."""

from __future__ import annotations

import sys
from pathlib import Path

_OCR_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _OCR_ROOT.parent
for _p in (str(_REPO_ROOT), str(_OCR_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask1  # noqa: E402
from shared.schemas.document_schema import PDFPageType, ReadingOrderMode  # noqa: E402
from src.ingestion.pdf_loader import inspect_pdf  # noqa: E402
from src.pipeline.ocr_orchestrator import transcribe_pdf  # noqa: E402
from src.recognition.script_identifier import ScriptIdentifier  # noqa: E402
from tests.fixtures.pdf_generator import (  # noqa: E402
    create_scanned_image_pdf,
    create_single_column_dictionary_pdf,
    create_two_column_dictionary_pdf,
)


def test_single_column_native_transcription_and_markup(tmp_path: Path) -> None:
    pdf_path, gold = create_single_column_dictionary_pdf(tmp_path / "single_col.pdf")
    inspection = inspect_pdf(pdf_path)
    assert inspection.overall_type == PDFPageType.NATIVE
    assert inspection.num_pages == 1

    result = transcribe_pdf(pdf_path)
    assert len(result.pages) == 1
    assert result.pages[0].num_columns == 1
    assert "Digitized by Google" not in result.full_text
    assert "- 12 -" not in result.full_text

    metrics = evaluate_subtask1(gold, result.full_text)
    assert metrics.gcer == 0.0
    assert metrics.wer == 0.0
    assert metrics.markup_f1 == 1.0
    assert metrics.read_order_error == 0.0


def test_two_column_reading_order(tmp_path: Path) -> None:
    pdf_path, gold = create_two_column_dictionary_pdf(tmp_path / "two_col.pdf")
    result = transcribe_pdf(pdf_path)
    page = result.pages[0]
    assert page.num_columns == 2
    assert page.reading_order_mode == ReadingOrderMode.COLUMN_FIRST

    metrics = evaluate_subtask1(gold, result.full_text)
    assert metrics.gcer == 0.0
    assert metrics.wer == 0.0
    assert metrics.markup_f1 == 1.0
    assert metrics.read_order_error == 0.0


def test_scanned_pdf_fallback_preserves_uncertainty(tmp_path: Path) -> None:
    pdf_path = create_scanned_image_pdf(tmp_path / "scanned.pdf")
    inspection = inspect_pdf(pdf_path, render_dir=tmp_path / "renders")
    assert inspection.overall_type == PDFPageType.SCANNED
    assert inspection.pages[0].rendered_image_path is not None

    result = transcribe_pdf(pdf_path, render_dir=tmp_path / "renders", ocr_backend="fallback")
    page = result.pages[0]
    assert page.uncertain_line_count > 0
    assert any(ln.uncertain for ln in page.lines)


def test_scanned_pdf_rapidocr_reads_image(tmp_path: Path) -> None:
    pdf_path = create_scanned_image_pdf(tmp_path / "scanned_real.pdf")
    result = transcribe_pdf(pdf_path, render_dir=tmp_path / "renders", ocr_backend="auto")
    page = result.pages[0]
    assert "KARA" in page.plain_text
    assert "BORA" in page.plain_text


def test_script_identifier_multilingual() -> None:
    assert ScriptIdentifier.detect_script("аплёратвака") == ("Cyrillic", "LTR")
    assert ScriptIdentifier.detect_script("مرحبا") == ("Arabic", "RTL")
    assert ScriptIdentifier.detect_script("नमस्ते") == ("Devanagari", "LTR")
    _, direction = ScriptIdentifier.detect_script("KÁRA مرحبا")
    assert direction == "MIXED"


def test_subtask1_metrics_penalize_order_and_markup_errors() -> None:
    gold = "<b>ABAK</b> <i>n.</i> Dawn.\n<b>BÁLA</b> <i>n.</i> Shore."
    swapped = "<b>BÁLA</b> <i>n.</i> Shore.\n<b>ABAK</b> <i>n.</i> Dawn."
    m = evaluate_subtask1(gold, swapped)
    assert m.read_order_error == 1.0
    assert m.markup_f1 == 1.0

    no_markup = "ABAK n. Dawn.\nBÁLA n. Shore."
    m2 = evaluate_subtask1(gold, no_markup)
    assert m2.gcer == 0.0
    assert m2.markup_f1 == 0.0
