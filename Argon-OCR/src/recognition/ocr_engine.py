"""Argon-OCR Recognition Engine: Pluggable OCR backends with candidate & uncertainty preservation."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import fitz

from shared.schemas.document_schema import BoundingBox
from shared.schemas.transcription_schema import TextLine, TextSpan, WordCandidate
from src.recognition.script_identifier import ScriptIdentifier


class BaseOCRBackend(ABC):
    name: str = "base"

    @abstractmethod
    def is_available(self) -> bool:
        ...

    @abstractmethod
    def extract_page_lines(
        self,
        pdf_path: Path,
        page_index: int,
        rendered_image_path: Optional[Path] = None,
        languages: Optional[List[str]] = None,
    ) -> Tuple[List[TextLine], float, float]:
        ...


class NativePDFBackend(BaseOCRBackend):
    name = "native_pdf"

    def is_available(self) -> bool:
        return True

    @staticmethod
    def _is_bold(font_name: str, flags: int) -> bool:
        if flags & 16:
            return True
        fn = font_name.lower()
        return any(k in fn for k in ("bold", "heavy", "black", "demi", "semibold", "-bd", "bx"))

    @staticmethod
    def _is_italic(font_name: str, flags: int) -> bool:
        if flags & 2:
            return True
        fn = font_name.lower()
        return any(k in fn for k in ("italic", "oblique", "slant", "-it", "kursiv"))

    def extract_page_lines(
        self,
        pdf_path: Path,
        page_index: int,
        rendered_image_path: Optional[Path] = None,
        languages: Optional[List[str]] = None,
    ) -> Tuple[List[TextLine], float, float]:
        doc = fitz.open(str(pdf_path))
        try:
            page = doc.load_page(page_index)
            pw, ph = float(page.rect.width), float(page.rect.height)
            data = page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)
            lines: List[TextLine] = []
            line_counter = 0

            for block in data.get("blocks", []):
                if block.get("type", 0) != 0:
                    continue
                for raw_line in block.get("lines", []):
                    spans: List[TextSpan] = []
                    for s_idx, raw_span in enumerate(raw_line.get("spans", [])):
                        txt = raw_span.get("text", "")
                        if not txt:
                            continue
                        bb = raw_span.get("bbox", (0, 0, 0, 0))
                        font_name = str(raw_span.get("font", ""))
                        flags = int(raw_span.get("flags", 0))
                        font_size = float(raw_span.get("size", 0.0))
                        script, direction = ScriptIdentifier.detect_script(txt)
                        spans.append(
                            TextSpan(
                                span_id=f"p{page_index+1}_l{line_counter}_s{s_idx}",
                                text=txt,
                                bbox=BoundingBox(
                                    x0=float(bb[0]), y0=float(bb[1]),
                                    x1=float(bb[2]), y1=float(bb[3]),
                                    page_width=pw, page_height=ph,
                                ),
                                is_bold=self._is_bold(font_name, flags),
                                is_italic=self._is_italic(font_name, flags),
                                font_name=font_name,
                                font_size=round(font_size, 2),
                                confidence=1.0,
                                script=script,
                                direction=direction,
                                candidates=[WordCandidate(text=txt, confidence=1.0, source="native_pdf")],
                                uncertain=False,
                            )
                        )
                    if not spans:
                        continue
                    lb = raw_line.get("bbox", (0, 0, 0, 0))
                    raw_text = "".join(sp.text for sp in spans)
                    if not raw_text.strip():
                        continue
                    lines.append(
                        TextLine(
                            line_id=f"p{page_index+1}_l{line_counter}",
                            page_number=page_index + 1,
                            bbox=BoundingBox(
                                x0=float(lb[0]), y0=float(lb[1]),
                                x1=float(lb[2]), y1=float(lb[3]),
                                page_width=pw, page_height=ph,
                            ),
                            spans=spans,
                            raw_text=raw_text,
                            confidence=1.0,
                            uncertain=False,
                        )
                    )
                    line_counter += 1
            return lines, pw, ph
        finally:
            doc.close()


class TesseractOCRBackend(BaseOCRBackend):
    name = "tesseract"

    def is_available(self) -> bool:
        if shutil.which("tesseract") is None:
            return False
        try:
            import pytesseract  # noqa: F401
            return True
        except ImportError:
            return False

    def extract_page_lines(
        self,
        pdf_path: Path,
        page_index: int,
        rendered_image_path: Optional[Path] = None,
        languages: Optional[List[str]] = None,
    ) -> Tuple[List[TextLine], float, float]:
        if not self.is_available():
            raise RuntimeError("Tesseract binary or pytesseract is not installed.")
        import pytesseract
        from PIL import Image

        if rendered_image_path is None or not rendered_image_path.exists():
            raise FileNotFoundError("Rendered page PNG is required for TesseractOCRBackend.")

        img = Image.open(rendered_image_path)
        pw, ph = float(img.width), float(img.height)
        lang_str = "+".join(languages) if languages else "eng"
        data = pytesseract.image_to_data(img, lang=lang_str, output_type=pytesseract.Output.DICT)

        grouped: Dict[Tuple[int, int, int], List[int]] = {}
        for i in range(len(data["text"])):
            txt = (data["text"][i] or "").strip()
            if not txt:
                continue
            key = (int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i]))
            grouped.setdefault(key, []).append(i)

        lines: List[TextLine] = []
        for l_idx, (_, indices) in enumerate(grouped.items()):
            spans: List[TextSpan] = []
            confs: List[float] = []
            for s_idx, i in enumerate(indices):
                word = data["text"][i]
                raw_conf = float(data["conf"][i])
                conf = max(0.0, min(1.0, raw_conf / 100.0)) if raw_conf >= 0 else 0.5
                confs.append(conf)
                x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
                script, direction = ScriptIdentifier.detect_script(word)
                sep = " " if s_idx < len(indices) - 1 else ""
                spans.append(
                    TextSpan(
                        span_id=f"p{page_index+1}_l{l_idx}_s{s_idx}",
                        text=word + sep,
                        bbox=BoundingBox(
                            x0=float(x), y0=float(y),
                            x1=float(x + w), y1=float(y + h),
                            page_width=pw, page_height=ph,
                        ),
                        confidence=round(conf, 3),
                        script=script,
                        direction=direction,
                        candidates=[WordCandidate(text=word, confidence=round(conf, 3), source="tesseract")],
                        uncertain=conf < 0.72,
                    )
                )
            x0 = min(sp.bbox.x0 for sp in spans)
            y0 = min(sp.bbox.y0 for sp in spans)
            x1 = max(sp.bbox.x1 for sp in spans)
            y1 = max(sp.bbox.y1 for sp in spans)
            raw_text = "".join(sp.text for sp in spans).rstrip()
            mean_c = sum(confs) / len(confs) if confs else 0.0
            lines.append(
                TextLine(
                    line_id=f"p{page_index+1}_l{l_idx}",
                    page_number=page_index + 1,
                    bbox=BoundingBox(x0=x0, y0=y0, x1=x1, y1=y1, page_width=pw, page_height=ph),
                    spans=spans,
                    raw_text=raw_text,
                    confidence=round(mean_c, 3),
                    uncertain=mean_c < 0.72,
                )
            )
        return lines, pw, ph


class OpenCVLayoutFallbackBackend(BaseOCRBackend):
    """CPU-only fallback for scanned pages when external OCR binaries are unavailable."""

    name = "opencv_region_fallback"

    def is_available(self) -> bool:
        return True

    def extract_page_lines(
        self,
        pdf_path: Path,
        page_index: int,
        rendered_image_path: Optional[Path] = None,
        languages: Optional[List[str]] = None,
    ) -> Tuple[List[TextLine], float, float]:
        if rendered_image_path is None or not rendered_image_path.exists():
            return [], 1.0, 1.0
        img = cv2.imread(str(rendered_image_path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            return [], 1.0, 1.0
        ph, pw = float(img.shape[0]), float(img.shape[1])
        _, thresh = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(15, int(pw * 0.02)), 3))
        dilated = cv2.dilate(thresh, kernel, iterations=1)
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        boxes = []
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if w >= 20 and h >= 8:
                boxes.append((x, y, x + w, y + h))
        boxes.sort(key=lambda b: (b[1], b[0]))

        lines: List[TextLine] = []
        for l_idx, (x0, y0, x1, y1) in enumerate(boxes):
            placeholder = f"[OCR_UNAVAILABLE_REGION_{l_idx + 1}]"
            bbox = BoundingBox(x0=float(x0), y0=float(y0), x1=float(x1), y1=float(y1), page_width=pw, page_height=ph)
            lines.append(
                TextLine(
                    line_id=f"p{page_index+1}_l{l_idx}",
                    page_number=page_index + 1,
                    bbox=bbox,
                    spans=[
                        TextSpan(
                            span_id=f"p{page_index+1}_l{l_idx}_s0",
                            text=placeholder,
                            bbox=bbox,
                            confidence=0.0,
                            uncertain=True,
                        )
                    ],
                    raw_text=placeholder,
                    confidence=0.0,
                    uncertain=True,
                )
            )
        return lines, pw, ph


def select_ocr_backend(preferred: str = "auto") -> Dict[str, BaseOCRBackend]:
    native = NativePDFBackend()
    tess = TesseractOCRBackend()
    fallback = OpenCVLayoutFallbackBackend()
    if preferred == "tesseract" and tess.is_available():
        scanned: BaseOCRBackend = tess
    elif preferred == "auto":
        scanned = tess if tess.is_available() else fallback
    else:
        scanned = fallback
    return {"native": native, "scanned": scanned}
