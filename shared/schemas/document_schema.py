"""Shared document & bounding-box schemas across ARGON systems."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PDFPageType(str, Enum):
    NATIVE = "native"
    SCANNED = "scanned"
    HYBRID = "hybrid"
    EMPTY = "empty"


class ReadingOrderMode(str, Enum):
    COLUMN_FIRST = "column_first"
    ROW_FIRST = "row_first"
    SINGLE_COLUMN = "single_column"


class BoundingBox(BaseModel):
    """Bounding box in PDF/image coordinates."""
    x0: float
    y0: float
    x1: float
    y1: float
    page_width: float = 1.0
    page_height: float = 1.0

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.y1 - self.y0)

    @property
    def cx(self) -> float:
        return 0.5 * (self.x0 + self.x1)

    @property
    def cy(self) -> float:
        return 0.5 * (self.y0 + self.y1)


class PageQualityReport(BaseModel):
    dpi_estimate: float = 0.0
    blur_score: float = 0.0
    contrast_score: float = 0.0
    skew_angle_deg: float = 0.0
    orientation_deg: int = 0
    is_low_quality: bool = False


class PageInfo(BaseModel):
    page_number: int
    page_type: PDFPageType
    width: float
    height: float
    native_char_count: int = 0
    image_count: int = 0
    rendered_image_path: Optional[str] = None
    quality: PageQualityReport = Field(default_factory=PageQualityReport)
    is_introductory: bool = False


class DocumentInspection(BaseModel):
    document_id: str
    source_path: str
    num_pages: int
    overall_type: PDFPageType
    metadata: Dict[str, Any] = Field(default_factory=dict)
    pages: List[PageInfo] = Field(default_factory=list)
    intro_pages: List[int] = Field(default_factory=list)
