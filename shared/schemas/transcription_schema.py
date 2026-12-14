"""Shared transcription schemas for ARGON-OCR output and ARGON-LEX handoff."""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field

from shared.schemas.document_schema import BoundingBox, PDFPageType, ReadingOrderMode


class WordCandidate(BaseModel):
    text: str
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = "primary"


class TextSpan(BaseModel):
    span_id: str
    text: str
    bbox: BoundingBox
    is_bold: bool = False
    is_italic: bool = False
    font_name: Optional[str] = None
    font_size: Optional[float] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    script: str = "Unknown"
    direction: str = "LTR"
    candidates: List[WordCandidate] = Field(default_factory=list)
    uncertain: bool = False


class TextLine(BaseModel):
    line_id: str
    page_number: int
    column_index: int = 0
    order_index: int = 0
    bbox: BoundingBox
    indent_px: float = 0.0
    spans: List[TextSpan] = Field(default_factory=list)
    raw_text: str = ""
    marked_text: str = ""
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain: bool = False
    is_header_or_footer: bool = False
    is_watermark: bool = False


class PageTranscription(BaseModel):
    document_id: str
    page_number: int
    page_type: PDFPageType
    reading_order_mode: ReadingOrderMode
    num_columns: int = 1
    scripts_detected: List[str] = Field(default_factory=list)
    lines: List[TextLine] = Field(default_factory=list)
    plain_text: str = ""
    mean_confidence: float = 1.0
    uncertain_line_count: int = 0
    backend_used: str = "native_pdf"


class DocumentTranscription(BaseModel):
    document_id: str
    source_path: str
    pages: List[PageTranscription] = Field(default_factory=list)
    full_text: str = ""
    runtime_seconds: float = 0.0
    peak_memory_mb: float = 0.0


class Subtask1Metrics(BaseModel):
    gcer: float
    wer: float
    markup_f1: float
    markup_precision: float = 0.0
    markup_recall: float = 0.0
    read_order_error: float
    evaluator_source: str = "argon_local_st2027_compatible"
