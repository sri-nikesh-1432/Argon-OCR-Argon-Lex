"""Argon-OCR Orchestrator: Independent Subtask 1 PDF -> Faithful Transcription pipeline."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import List, Optional

from shared.schemas.document_schema import PDFPageType, ReadingOrderMode
from shared.schemas.transcription_schema import DocumentTranscription, PageTranscription
from src.ingestion.pdf_loader import inspect_pdf
from src.layout.column_detector import resolve_reading_order
from src.markup.markup_reconstructor import reconstruct_line_markup
from src.recognition.ocr_engine import select_ocr_backend


def transcribe_pdf(
    pdf_path: str | Path,
    render_dir: Optional[str | Path] = None,
    reading_order_mode: ReadingOrderMode | str = "auto",
    ocr_backend: str = "auto",
    languages: Optional[List[str]] = None,
    intro_pages: Optional[List[int]] = None,
    include_intro_in_output: bool = False,
) -> DocumentTranscription:
    t0 = time.perf_counter()
    tracemalloc.start()

    path = Path(pdf_path)
    inspection = inspect_pdf(
        path,
        render_dir=render_dir,
        render_native_previews=False,
        intro_page_numbers=intro_pages,
    )
    backends = select_ocr_backend(preferred=ocr_backend)

    page_results: List[PageTranscription] = []
    page_texts: List[str] = []

    for p_info in inspection.pages:
        if p_info.is_introductory and not include_intro_in_output:
            continue
        p_idx = p_info.page_number - 1
        # Pure NATIVE PDFs use exact embedded text; SCANNED and HYBRID (e.g. HathiTrust scans
        # with noisy hidden OCR layers) use visual OCR when a real visual backend is available.
        if p_info.page_type == PDFPageType.NATIVE:
            backend = backends["native"]
        elif p_info.page_type == PDFPageType.HYBRID and backends["scanned"].name == "opencv_region_fallback":
            backend = backends["native"]
        else:
            backend = backends["scanned"]
        rendered = Path(p_info.rendered_image_path) if p_info.rendered_image_path else None
        raw_lines, pw, ph = backend.extract_page_lines(
            path, p_idx, rendered_image_path=rendered, languages=languages
        )

        ordered_lines, num_cols, resolved_mode = resolve_reading_order(
            raw_lines, page_width=pw, page_height=ph, mode=reading_order_mode
        )

        scripts = set()
        for ln in ordered_lines:
            ln.marked_text = reconstruct_line_markup(ln.spans)
            for sp in ln.spans:
                if sp.script and sp.script != "Unknown":
                    scripts.add(sp.script)

        plain_text = "\n".join(ln.marked_text for ln in ordered_lines if ln.marked_text)
        confs = [ln.confidence for ln in ordered_lines]
        mean_conf = round(sum(confs) / len(confs), 4) if confs else 1.0
        uncertain_cnt = sum(1 for ln in ordered_lines if ln.uncertain)

        page_results.append(
            PageTranscription(
                document_id=inspection.document_id,
                page_number=p_info.page_number,
                page_type=p_info.page_type,
                reading_order_mode=resolved_mode,
                num_columns=num_cols,
                scripts_detected=sorted(scripts),
                lines=ordered_lines,
                plain_text=plain_text,
                mean_confidence=mean_conf,
                uncertain_line_count=uncertain_cnt,
                backend_used=backend.name,
            )
        )
        if plain_text:
            page_texts.append(plain_text)

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed = round(time.perf_counter() - t0, 4)

    return DocumentTranscription(
        document_id=inspection.document_id,
        source_path=inspection.source_path,
        pages=page_results,
        full_text="\n".join(page_texts),
        runtime_seconds=elapsed,
        peak_memory_mb=round(peak_bytes / (1024 * 1024), 3),
    )
