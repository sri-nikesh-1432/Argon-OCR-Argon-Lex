"""Argon-OCR Ingestion: PDF classification, native text inspection, and selective page rendering."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List, Optional

import cv2
import fitz
import numpy as np

from shared.schemas.document_schema import (
    DocumentInspection,
    PageInfo,
    PageQualityReport,
    PDFPageType,
)


def compute_document_id(pdf_path: Path) -> str:
    h = hashlib.sha256()
    with pdf_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return f"{pdf_path.stem}_{h.hexdigest()[:10]}"


def classify_page_type(native_char_count: int, image_count: int) -> PDFPageType:
    if native_char_count >= 25 and image_count == 0:
        return PDFPageType.NATIVE
    if native_char_count >= 25 and image_count > 0:
        return PDFPageType.HYBRID
    if native_char_count < 25 and image_count > 0:
        return PDFPageType.SCANNED
    return PDFPageType.EMPTY


def analyze_image_quality(img_bgr: np.ndarray) -> PageQualityReport:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if img_bgr.ndim == 3 else img_bgr
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast_score = float(gray.std())

    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))
    skew_deg = 0.0
    if len(coords) > 100:
        if len(coords) > 20000:
            idx = np.linspace(0, len(coords) - 1, 20000, dtype=int)
            coords = coords[idx]
        rect = cv2.minAreaRect(coords[:, ::-1].astype(np.float32))
        angle = rect[-1]
        if angle < -45:
            angle = 90 + angle
        elif angle > 45:
            angle = angle - 90
        skew_deg = float(round(angle, 2))

    is_low_quality = blur_score < 40.0 or contrast_score < 20.0
    return PageQualityReport(
        dpi_estimate=200.0,
        blur_score=round(blur_score, 2),
        contrast_score=round(contrast_score, 2),
        skew_angle_deg=skew_deg,
        orientation_deg=0,
        is_low_quality=is_low_quality,
    )


def render_page_to_png(doc: fitz.Document, page_index: int, output_dir: Path, dpi: int = 250) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"page_{page_index + 1:04d}.png"
    if out_path.exists():
        return out_path
    page = doc.load_page(page_index)
    zoom = dpi / 72.0
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    pix.save(str(out_path))
    return out_path


def inspect_pdf(
    pdf_path: str | Path,
    render_dir: Optional[str | Path] = None,
    render_native_previews: bool = False,
    intro_page_numbers: Optional[List[int]] = None,
    dpi: int = 250,
) -> DocumentInspection:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {path.suffix}")

    doc_id = compute_document_id(path)
    doc = fitz.open(str(path))
    intro_set = set(intro_page_numbers or [])
    pages: List[PageInfo] = []

    try:
        for i in range(len(doc)):
            page = doc.load_page(i)
            text = page.get_text("text") or ""
            native_chars = len(text.strip())
            images = page.get_images(full=False)
            p_type = classify_page_type(native_chars, len(images))
            rect = page.rect

            rendered_path: Optional[str] = None
            quality = PageQualityReport(orientation_deg=int(page.rotation or 0))

            should_render = render_dir is not None and (
                p_type in (PDFPageType.SCANNED, PDFPageType.HYBRID) or render_native_previews
            )
            if should_render and render_dir is not None:
                png_path = render_page_to_png(doc, i, Path(render_dir), dpi=dpi)
                rendered_path = str(png_path)
                img = cv2.imread(str(png_path))
                if img is not None:
                    quality = analyze_image_quality(img)
                    quality.dpi_estimate = float(dpi)
                    quality.orientation_deg = int(page.rotation or 0)

            pages.append(
                PageInfo(
                    page_number=i + 1,
                    page_type=p_type,
                    width=float(rect.width),
                    height=float(rect.height),
                    native_char_count=native_chars,
                    image_count=len(images),
                    rendered_image_path=rendered_path,
                    quality=quality,
                    is_introductory=(i + 1) in intro_set,
                )
            )

        types = {p.page_type for p in pages if p.page_type != PDFPageType.EMPTY}
        if not types:
            overall = PDFPageType.EMPTY
        elif len(types) == 1:
            overall = next(iter(types))
        else:
            overall = PDFPageType.HYBRID

        meta = {k: str(v) for k, v in (doc.metadata or {}).items() if v}
        return DocumentInspection(
            document_id=doc_id,
            source_path=str(path.resolve()),
            num_pages=len(doc),
            overall_type=overall,
            metadata=meta,
            pages=pages,
            intro_pages=sorted(intro_set),
        )
    finally:
        doc.close()
