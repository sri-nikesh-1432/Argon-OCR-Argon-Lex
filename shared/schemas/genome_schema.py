"""Shared Dictionary Genome & MDF schemas."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RuleStatus(str, Enum):
    OBSERVED = "observed"
    INFERRED = "inferred"
    CONFIRMED = "confirmed"
    UNCERTAIN = "uncertain"
    CONFLICTING = "conflicting"


class RuleDimension(str, Enum):
    LEXICAL = "lexical"
    STRUCTURAL = "structural"
    VISUAL = "visual"
    LINGUISTIC = "linguistic"
    CONSTRAINT = "constraint"


class AbbreviationEntry(BaseModel):
    abbr: str
    expansion: str
    mdf_marker: Optional[str] = None
    pos_tag: Optional[str] = None
    source_page: Optional[int] = None
    source_quote: str = ""
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    status: RuleStatus = RuleStatus.OBSERVED


class GenomeRule(BaseModel):
    rule_id: str
    dimension: RuleDimension
    name: str
    description: str
    pattern: Optional[str] = None
    action: Dict[str, Any] = Field(default_factory=dict)
    status: RuleStatus = RuleStatus.INFERRED
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    discovery_method: str = "pattern_induction"
    supporting_pages: List[int] = Field(default_factory=list)
    supporting_examples: List[str] = Field(default_factory=list)
    contradictory_observations: List[str] = Field(default_factory=list)
    version: int = 1
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class DictionaryGenome(BaseModel):
    genome_id: str
    dictionary_id: str
    version: int = 1
    languages: List[str] = Field(default_factory=list)
    scripts: List[str] = Field(default_factory=list)
    abbreviations: List[AbbreviationEntry] = Field(default_factory=list)
    rules: List[GenomeRule] = Field(default_factory=list)
    field_transitions: Dict[str, List[str]] = Field(default_factory=dict)
    entry_start_markers: List[str] = Field(default_factory=lambda: ["bold_leading"])
    sense_numbering_style: str = "numeric_dot"
    cross_reference_markers: List[str] = Field(default_factory=lambda: ["cf.", "see", "s.", "v.", "ср."])
    gloss_language_marker: str = "ge"
    intro_sources: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def get_pos_abbreviations(self) -> Dict[str, str]:
        return {
            a.abbr.rstrip(".").lower(): a.expansion
            for a in self.abbreviations
            if a.mdf_marker == "ps" or a.pos_tag is not None
        }


class MDFField(BaseModel):
    marker: str
    value: str
    sense_number: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain: bool = False
    source_line_indices: List[int] = Field(default_factory=list)
    supporting_rule_ids: List[str] = Field(default_factory=list)
    reason: Optional[str] = None


class MDFEntry(BaseModel):
    entry_id: str
    headword: str
    homonym: Optional[str] = None
    fields: List[MDFField] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    uncertain: bool = False
    source_line_indices: List[int] = Field(default_factory=list)


class MDFDocument(BaseModel):
    dictionary_id: str
    entries: List[MDFEntry] = Field(default_factory=list)
    raw_mdf: str = ""
    genome_id: Optional[str] = None
    genome_version: Optional[int] = None


class MDFValidationIssue(BaseModel):
    severity: str
    line_number: int
    entry_index: int
    marker: str
    message: str


class MDFValidationReport(BaseModel):
    valid: bool
    num_entries: int
    num_fields: int
    issues: List[MDFValidationIssue] = Field(default_factory=list)
    validator_source: str = "argon_local_st2027_compatible"


class Subtask2Metrics(BaseModel):
    entry_f1: float
    entry_precision: float = 0.0
    entry_recall: float = 0.0
    mdf_fields_f1: float
    mdf_fields_precision: float = 0.0
    mdf_fields_recall: float = 0.0
    field_order_accuracy: float = 0.0
    read_order_error: float = 0.0
    evaluator_source: str = "argon_local_st2027_compatible"
