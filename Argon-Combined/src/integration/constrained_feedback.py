"""Evidence-Constrained OCR-Parser Feedback Engine.

Linguistic/structural constraints from the Dictionary Genome can re-rank *existing*
visibly plausible OCR candidates when visual confidence is genuinely ambiguous,
but NEVER fabricate text or silently override high-confidence visual evidence.
"""

from __future__ import annotations

from typing import List
from pydantic import BaseModel, Field

from shared.schemas.genome_schema import DictionaryGenome
from shared.schemas.transcription_schema import DocumentTranscription


class FeedbackDecision(BaseModel):
    page_number: int
    line_id: str
    span_id: str
    original_text: str
    selected_text: str
    visual_confidence: float
    linguistic_confidence: float
    conflict_detected: bool = False
    changed: bool = False
    reason: str


class FeedbackReport(BaseModel):
    decisions: List[FeedbackDecision] = Field(default_factory=list)
    applied_count: int = 0
    preserved_ambiguous_count: int = 0


def apply_constrained_feedback(
    transcription: DocumentTranscription,
    genome: DictionaryGenome,
    ambiguity_threshold: float = 0.80,
) -> tuple[DocumentTranscription, FeedbackReport]:
    """Re-rank ambiguous OCR span candidates using Dictionary Genome conventions."""
    updated = transcription.model_copy(deep=True)
    report = FeedbackReport()

    known_abbrs = {a.abbr.lower() for a in genome.abbreviations}
    known_abbrs.update(m.lower() for m in genome.cross_reference_markers)

    line_texts: List[str] = []
    for page in updated.pages:
        page_lines: List[str] = []
        for line in page.lines:
            for sp in line.spans:
                if sp.confidence >= ambiguity_threshold or len(sp.candidates) <= 1:
                    continue

                # Only consider candidates that are visually close and present in OCR lattice
                best_cand = sp.candidates[0]
                best_score = best_cand.confidence
                chosen_reason = "Preserved primary visual candidate (no stronger Genome evidence)."
                changed = False

                for cand in sp.candidates[1:]:
                    c_low = cand.text.strip().lower()
                    # Check if candidate matches a known dictionary abbreviation or cross-ref
                    ling_bonus = 0.25 if c_low in known_abbrs else 0.0
                    # Do not allow linguistic bonus to override a vastly stronger visual candidate
                    if cand.confidence >= 0.45 and (cand.confidence + ling_bonus) > best_score:
                        best_cand = cand
                        best_score = cand.confidence + ling_bonus
                        changed = cand.text != sp.text
                        chosen_reason = (
                            f"Selected visually plausible candidate '{cand.text}' "
                            f"(vis={cand.confidence:.2f}) matching Dictionary Genome convention."
                        )

                if changed:
                    orig = sp.text
                    sp.text = best_cand.text
                    sp.confidence = round(min(0.95, best_cand.confidence + 0.1), 3)
                    sp.uncertain = sp.confidence < ambiguity_threshold
                    report.applied_count += 1
                    report.decisions.append(
                        FeedbackDecision(
                            page_number=page.page_number,
                            line_id=line.line_id,
                            span_id=sp.span_id,
                            original_text=orig,
                            selected_text=sp.text,
                            visual_confidence=best_cand.confidence,
                            linguistic_confidence=0.9 if best_cand.text.strip().lower() in known_abbrs else 0.5,
                            changed=True,
                            reason=chosen_reason,
                        )
                    )
                else:
                    report.preserved_ambiguous_count += 1
                    report.decisions.append(
                        FeedbackDecision(
                            page_number=page.page_number,
                            line_id=line.line_id,
                            span_id=sp.span_id,
                            original_text=sp.text,
                            selected_text=sp.text,
                            visual_confidence=sp.confidence,
                            linguistic_confidence=0.5,
                            conflict_detected=True,
                            changed=False,
                            reason="Irreducibly ambiguous: preserved original visual hypothesis.",
                        )
                    )

            # Rebuild line text if spans changed
            line.raw_text = "".join(s.text for s in line.spans)
            if line.marked_text:
                page_lines.append(line.marked_text)
        page.plain_text = "\n".join(page_lines)
        if page.plain_text:
            line_texts.append(page.plain_text)

    updated.full_text = "\n".join(line_texts)
    return updated, report
