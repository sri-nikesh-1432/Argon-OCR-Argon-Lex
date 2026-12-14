"""Synthetic multilingual dictionary PDF fixtures for testing without gated data."""

from __future__ import annotations

from pathlib import Path
import fitz  # PyMuPDF


def create_single_column_dictionary_pdf(out_path: Path) -> tuple[Path, str]:
    """Create a native single-column dictionary PDF with bold headwords, italic POS, and diacritics.

    Returns (pdf_path, expected_gold_transcription).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)

    # Running header (top margin)
    page.insert_text((270, 35), "- 12 -", fontsize=9, fontname="helv")

    y = 80
    entries = [
        [("DÏM'-E", "hebo"), (" ", "helv"), ("v.", "heit"), (" To make sonorous, big, as the voice.", "helv")],
        [("  ", "helv"), ("Odïme uyu ke itöñ", "heit"), (" He makes his voice big in his throat.", "helv")],
        [("ABAK", "hebo"), (" ", "helv"), ("n.", "heit"), (" 1. Dawn, early morning; 2. East.", "helv")],
        [("KÁRA", "hebo"), (" ", "helv"), ("adj.", "heit"), (" Dark, deep-colored; ", "helv"), ("cf.", "heit"), (" KÁR-A.", "helv")],
    ]
    gold_lines = [
        "<b>DÏM'-E</b> <i>v.</i> To make sonorous, big, as the voice.",
        "<i>Odïme uyu ke itöñ</i> He makes his voice big in his throat.",
        "<b>ABAK</b> <i>n.</i> 1. Dawn, early morning; 2. East.",
        "<b>KÁRA</b> <i>adj.</i> Dark, deep-colored; <i>cf.</i> KÁR-A.",
    ]

    for spans in entries:
        x = 60.0
        for txt, font in spans:
            page.insert_text((x, y), txt, fontsize=11, fontname=font)
            x += fitz.get_text_length(txt, fontname=font, fontsize=11)
        y += 22

    # Scanning watermark at bottom
    page.insert_text((60, 815), "Digitized by Google", fontsize=8, fontname="helv")
    doc.save(str(out_path))
    doc.close()
    return out_path, "\n".join(gold_lines)


def create_two_column_dictionary_pdf(out_path: Path) -> tuple[Path, str]:
    """Create a 2-column dictionary PDF with independent columns (column-first reading order)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)

    col1 = [
        [("BÁLA", "hebo"), (" ", "helv"), ("n.", "heit"), (" River bank, shore.", "helv")],
        [("BÁLA-N", "hebo"), (" ", "helv"), ("v.", "heit"), (" To cross a river.", "helv")],
        [("BÉNI", "hebo"), (" ", "helv"), ("adj.", "heit"), (" Small, narrow.", "helv")],
        [("BÓRO", "hebo"), (" ", "helv"), ("n.", "heit"), (" Stone, pebble.", "helv")],
    ]
    col2 = [
        [("DÁMA", "hebo"), (" ", "helv"), ("n.", "heit"), (" Rainy season.", "helv")],
        [("DÉLU", "hebo"), (" ", "helv"), ("v.", "heit"), (" To plant millet.", "helv")],
        [("DÓGO", "hebo"), (" ", "helv"), ("n.", "heit"), (" Granary, storehouse.", "helv")],
        [("DÚKU", "hebo"), (" ", "helv"), ("adj.", "heit"), (" Deep, hollow.", "helv")],
    ]

    for col_x, rows in ((50.0, col1), (320.0, col2)):
        y = 90.0
        for spans in rows:
            x = col_x
            for txt, font in spans:
                page.insert_text((x, y), txt, fontsize=10.5, fontname=font)
                x += fitz.get_text_length(txt, fontname=font, fontsize=10.5)
            y += 24.0

    gold_lines = [
        "<b>BÁLA</b> <i>n.</i> River bank, shore.",
        "<b>BÁLA-N</b> <i>v.</i> To cross a river.",
        "<b>BÉNI</b> <i>adj.</i> Small, narrow.",
        "<b>BÓRO</b> <i>n.</i> Stone, pebble.",
        "<b>DÁMA</b> <i>n.</i> Rainy season.",
        "<b>DÉLU</b> <i>v.</i> To plant millet.",
        "<b>DÓGO</b> <i>n.</i> Granary, storehouse.",
        "<b>DÚKU</b> <i>adj.</i> Deep, hollow.",
    ]
    doc.save(str(out_path))
    doc.close()
    return out_path, "\n".join(gold_lines)


def create_scanned_image_pdf(out_path: Path) -> Path:
    """Create a purely image-based (scanned) PDF with no native text layer."""
    import numpy as np
    import cv2

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = np.full((600, 500, 3), 255, dtype=np.uint8)
    cv2.putText(img, "KARA adj. Dark", (40, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    cv2.putText(img, "BORA n. Stone", (40, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    tmp_png = out_path.with_suffix(".tmp.png")
    cv2.imwrite(str(tmp_png), img)

    doc = fitz.open()
    page = doc.new_page(width=500, height=600)
    page.insert_image(fitz.Rect(0, 0, 500, 600), filename=str(tmp_png))
    doc.save(str(out_path))
    doc.close()
    tmp_png.unlink(missing_ok=True)
    return out_path
