"""Argon-OCR Layout: Column detection and reading-order resolution."""

from __future__ import annotations

import re
from typing import List, Tuple

from shared.schemas.document_schema import ReadingOrderMode
from shared.schemas.transcription_schema import TextLine

_PAGE_NUM_RE = re.compile(r"^\s*(?:[-–—]?\s*\d{1,4}\s*[-–—]?|[ivxlcdm]{1,6})\s*$", re.IGNORECASE)
_WATERMARK_RE = re.compile(
    r"(digitized\s+by\s+google|generated\s+on\s+\d{4}|http://hdl\.handle\.net|original\s+from)",
    re.IGNORECASE,
)


def merge_same_baseline_fragments(lines: List[TextLine], page_width: float) -> List[TextLine]:
    """Merge horizontal fragments on the same visual y-baseline if separated by small word-space (< 3.5% page width).

    PyMuPDF sometimes splits bold/italic spans on the same line into separate line dicts;
    real multi-column gutters are wider (>= 5% of page width).
    """
    if not lines:
        return lines
    max_word_gap = max(12.0, 0.035 * page_width)
    # Sort into coarse 6pt y-bands, then strictly left-to-right by x0
    sorted_lines = sorted(lines, key=lambda ln: (round(ln.bbox.cy / 6.0), ln.bbox.x0))

    merged: List[TextLine] = []
    for ln in sorted_lines:
        if not merged:
            merged.append(ln)
            continue
        prev = merged[-1]
        y_tol = max(3.5, 0.45 * min(prev.bbox.height, ln.bbox.height))
        same_y = abs(prev.bbox.cy - ln.bbox.cy) <= y_tol
        h_gap = ln.bbox.x0 - prev.bbox.x1
        if same_y and -max(15.0, 0.03 * page_width) <= h_gap <= max_word_gap:
            prev.spans.extend(ln.spans)
            prev.spans.sort(key=lambda sp: sp.bbox.x0)
            prev.bbox.x0 = min(prev.bbox.x0, ln.bbox.x0)
            prev.bbox.y0 = min(prev.bbox.y0, ln.bbox.y0)
            prev.bbox.x1 = max(prev.bbox.x1, ln.bbox.x1)
            prev.bbox.y1 = max(prev.bbox.y1, ln.bbox.y1)
            prev.raw_text = "".join(sp.text for sp in prev.spans)
            prev.confidence = min(prev.confidence, ln.confidence)
            prev.uncertain = prev.uncertain or ln.uncertain
        else:
            merged.append(ln)
    return merged


def detect_columns(
    lines: List[TextLine],
    page_width: float,
    min_gap_ratio: float = 0.05,
    max_columns: int = 4,
) -> Tuple[int, List[Tuple[float, float]]]:
    """Detect column boundaries using x-interval projection on body lines."""
    body_lines = [
        ln for ln in lines
        if not ln.is_header_or_footer and not ln.is_watermark and ln.raw_text.strip()
    ]
    if len(body_lines) < 4 or page_width <= 0:
        return 1, [(0.0, page_width)]

    bins = 200
    occ = [0] * bins
    for ln in body_lines:
        if ln.bbox.width > 0.65 * page_width:
            continue
        b0 = max(0, min(bins - 1, int((ln.bbox.x0 / page_width) * bins)))
        b1 = max(0, min(bins - 1, int((ln.bbox.x1 / page_width) * bins)))
        for b in range(b0, b1 + 1):
            occ[b] += 1

    min_gap_bins = max(4, int(min_gap_ratio * bins))
    left_bound = int(0.18 * bins)
    right_bound = int(0.82 * bins)

    gutters: List[Tuple[int, int]] = []
    in_gap = False
    gap_start = 0
    for b in range(left_bound, right_bound + 1):
        if occ[b] == 0:
            if not in_gap:
                in_gap = True
                gap_start = b
        else:
            if in_gap:
                if b - gap_start >= min_gap_bins:
                    gutters.append((gap_start, b - 1))
                in_gap = False
    if in_gap and (right_bound + 1 - gap_start) >= min_gap_bins:
        gutters.append((gap_start, right_bound))

    # Require actual text on BOTH sides of any candidate gutter
    valid_gutters: List[Tuple[int, int]] = []
    for g0, g1 in gutters:
        has_left = any(occ[b] > 0 for b in range(0, g0))
        has_right = any(occ[b] > 0 for b in range(g1 + 1, bins))
        if has_left and has_right:
            valid_gutters.append((g0, g1))

    if not valid_gutters:
        return 1, [(0.0, page_width)]

    valid_gutters = sorted(valid_gutters, key=lambda g: g[1] - g[0], reverse=True)[: max_columns - 1]
    valid_gutters = sorted(valid_gutters, key=lambda g: g[0])

    splits = [0.0] + [((g[0] + g[1] + 1) * 0.5 / bins) * page_width for g in valid_gutters] + [page_width]
    col_ranges = [(splits[i], splits[i + 1]) for i in range(len(splits) - 1)]
    return len(col_ranges), col_ranges


def mark_headers_footers_watermarks(lines: List[TextLine], page_height: float) -> None:
    if not lines or page_height <= 0:
        return
    for ln in lines:
        txt = ln.raw_text.strip()
        if _WATERMARK_RE.search(txt):
            ln.is_watermark = True
            continue
        in_top = ln.bbox.y1 < 0.08 * page_height
        in_bottom = ln.bbox.y0 > 0.92 * page_height
        if (in_top or in_bottom) and (_PAGE_NUM_RE.match(txt) or len(txt) <= 40):
            if _PAGE_NUM_RE.match(txt) or (in_top and not any(ch in txt for ch in (";", ":"))):
                ln.is_header_or_footer = True


def infer_reading_order_mode(
    lines: List[TextLine],
    num_columns: int,
    col_ranges: List[Tuple[float, float]],
) -> ReadingOrderMode:
    if num_columns <= 1:
        return ReadingOrderMode.SINGLE_COLUMN

    col_lines: List[List[TextLine]] = [[] for _ in range(num_columns)]
    for ln in lines:
        if ln.is_header_or_footer or ln.is_watermark:
            continue
        cx = ln.bbox.cx
        assigned = 0
        for idx, (x0, x1) in enumerate(col_ranges):
            if x0 <= cx <= x1:
                assigned = idx
                break
        ln.column_index = assigned
        col_lines[assigned].append(ln)

    if len(col_lines[0]) >= 3 and len(col_lines[1]) >= 3:
        aligned_pairs = 0
        col1_bold_starts = sum(1 for ln in col_lines[1] if ln.spans and ln.spans[0].is_bold)
        for l0 in col_lines[0]:
            tol = max(3.0, 0.35 * l0.bbox.height)
            if any(abs(l0.bbox.cy - l1.bbox.cy) <= tol for l1 in col_lines[1]):
                aligned_pairs += 1
        if (aligned_pairs / max(1, len(col_lines[0]))) > 0.85 and col1_bold_starts == 0:
            return ReadingOrderMode.ROW_FIRST

    return ReadingOrderMode.COLUMN_FIRST


def resolve_reading_order(
    lines: List[TextLine],
    page_width: float,
    page_height: float,
    mode: ReadingOrderMode | str = "auto",
) -> Tuple[List[TextLine], int, ReadingOrderMode]:
    lines = merge_same_baseline_fragments(lines, page_width)
    mark_headers_footers_watermarks(lines, page_height)
    num_cols, col_ranges = detect_columns(lines, page_width)

    for ln in lines:
        cx = ln.bbox.cx
        assigned = 0
        for idx, (x0, x1) in enumerate(col_ranges):
            if x0 <= cx <= x1:
                assigned = idx
                break
        ln.column_index = assigned
        ln.indent_px = max(0.0, ln.bbox.x0 - col_ranges[assigned][0])

    for c_idx in range(num_cols):
        c_body = [
            ln for ln in lines
            if ln.column_index == c_idx and not ln.is_header_or_footer and not ln.is_watermark
        ]
        if c_body:
            min_x0 = min(ln.bbox.x0 for ln in c_body)
            for ln in c_body:
                ln.indent_px = round(max(0.0, ln.bbox.x0 - min_x0), 2)

    if mode == "auto" or mode is None:
        resolved_mode = infer_reading_order_mode(lines, num_cols, col_ranges)
    else:
        resolved_mode = ReadingOrderMode(mode)

    body = [ln for ln in lines if not ln.is_header_or_footer and not ln.is_watermark]
    if resolved_mode == ReadingOrderMode.ROW_FIRST and num_cols > 1:
        body.sort(key=lambda ln: (round(ln.bbox.cy / max(4.0, ln.bbox.height * 0.6)), ln.bbox.x0))
    else:
        body.sort(key=lambda ln: (ln.column_index, ln.bbox.y0, ln.bbox.x0))

    for idx, ln in enumerate(body):
        ln.order_index = idx

    return body, num_cols, resolved_mode
