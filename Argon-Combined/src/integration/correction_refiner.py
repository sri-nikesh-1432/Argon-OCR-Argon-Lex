"""Correction-Driven Grammar Refinement: turns recurring human corrections into testable rules."""

from __future__ import annotations

import re
from typing import List, Optional
from pydantic import BaseModel, Field

from shared.schemas.genome_schema import DictionaryGenome, GenomeRule, RuleDimension, RuleStatus
from shared.schemas.provenance_schema import HumanCorrection


class RuleProposal(BaseModel):
    proposal_id: str
    dictionary_id: str
    proposed_rule: GenomeRule
    triggering_correction_ids: List[str] = Field(default_factory=list)
    affected_line_count: int = 0
    approved: Optional[bool] = None


def propose_rule_from_corrections(
    dictionary_id: str,
    corrections: List[HumanCorrection],
    transcription_text: str,
    genome: DictionaryGenome,
    min_support: int = 2,
) -> List[RuleProposal]:
    """Analyze human corrections to propose reusable Dictionary Genome rules (requires approval)."""
    proposals: List[RuleProposal] = []
    pos_corrections = [
        c for c in corrections
        if c.target_type == "mdf_field" and c.corrected_value.startswith("\\ps ")
    ]
    if len(pos_corrections) >= min_support:
        # Extract recurring POS token
        tokens = [c.corrected_value.replace("\\ps ", "").strip() for c in pos_corrections]
        common_tok = max(set(tokens), key=tokens.count)
        matching_lines = [
            ln for ln in transcription_text.splitlines()
            if re.search(rf"(?<!\w){re.escape(common_tok)}(?!\w)", ln)
        ]
        rule = GenomeRule(
            rule_id=f"R_CORR_POS_{len(genome.rules) + 1}",
            dimension=RuleDimension.LEXICAL,
            name=f"Human-Induced POS Label ({common_tok})",
            description=f"Recurring correction indicates '{common_tok}' functions as a \\ps part-of-speech marker.",
            pattern=rf"(?<!\w){re.escape(common_tok)}(?!\w)",
            action={"field": "ps", "token": common_tok},
            status=RuleStatus.UNCERTAIN,
            confidence=0.82,
            discovery_method="correction_driven_refinement",
            supporting_examples=matching_lines[:3],
        )
        proposals.append(
            RuleProposal(
                proposal_id=f"prop_{len(proposals) + 1}",
                dictionary_id=dictionary_id,
                proposed_rule=rule,
                triggering_correction_ids=[c.correction_id for c in pos_corrections],
                affected_line_count=len(matching_lines),
            )
        )
    return proposals


def apply_rule_proposal(
    genome: DictionaryGenome,
    proposal: RuleProposal,
    approve: bool,
) -> DictionaryGenome:
    updated = genome.model_copy(deep=True)
    if approve:
        rule = proposal.proposed_rule.model_copy(deep=True)
        rule.status = RuleStatus.CONFIRMED
        updated.rules.append(rule)
        updated.version += 1
        proposal.approved = True
    else:
        proposal.approved = False
    return updated
