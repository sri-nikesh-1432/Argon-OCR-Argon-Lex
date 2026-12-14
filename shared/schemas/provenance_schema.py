"""Shared provenance and human-correction schemas."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field

from shared.schemas.document_schema import BoundingBox


class ProvenanceLink(BaseModel):
    """End-to-end link from PDF region -> transcription line -> MDF field."""
    provenance_id: str
    document_id: str
    page_number: int
    line_id: Optional[str] = None
    line_index: Optional[int] = None
    bbox: Optional[BoundingBox] = None
    selected_transcription: str = ""
    candidates: List[str] = Field(default_factory=list)
    mdf_entry_id: str
    mdf_marker: str
    mdf_value: str
    supporting_rule_ids: List[str] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain: bool = False
    correction_history: List[str] = Field(default_factory=list)


class HumanCorrection(BaseModel):
    """Recorded human correction on transcription or MDF field."""
    correction_id: str
    dictionary_id: str
    target_type: str  # "transcription_line" | "mdf_field" | "entry_boundary"
    target_id: str
    original_value: str
    corrected_value: str
    page_number: Optional[int] = None
    line_index: Optional[int] = None
    note: Optional[str] = None
    proposed_rule_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
