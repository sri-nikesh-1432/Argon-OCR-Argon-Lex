"""Argon-LEX Dictionary Genome Builder: discovers, represents, validates, and versions conventions."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from shared.schemas.genome_schema import (
    AbbreviationEntry,
    DictionaryGenome,
    GenomeRule,
    RuleDimension,
    RuleStatus,
)

_ABBR_PATTERNS = [
    re.compile(
        r"(?m)^\s*(?:<[bi]>)?([A-Za-zА-Яа-яЁё]{1,8}\.(?:\s*[A-Za-zА-Яа-яЁё]{1,6}\.)?)(?:</[bi]>)?\s*(?:=|:|—|–|-)\s*([^\n;]{2,60})"
    ),
    re.compile(r"(?m)^\s*<i>([A-Za-z]{1,6}\.)</i>\s+([A-Za-z][A-Za-z\s,/-]{2,50})$"),
]

_POS_KEYWORDS = {
    "noun", "verb", "transitive", "intransitive", "adjective", "adverb",
    "pronoun", "preposition", "conjunction", "interjection", "particle",
    "существительное", "глагол", "прилагательное", "наречие",
}


def extract_abbreviations_from_intro(
    intro_text: str,
    source_page: Optional[int] = None,
) -> List[AbbreviationEntry]:
    found: Dict[str, AbbreviationEntry] = {}
    for pat in _ABBR_PATTERNS:
        for m in pat.finditer(intro_text):
            abbr = m.group(1).strip()
            expansion = m.group(2).strip().rstrip(".")
            key = abbr.lower()
            if key in found:
                continue
            exp_low = expansion.lower()
            mdf_marker = None
            pos_tag = None
            if any(k in exp_low for k in _POS_KEYWORDS):
                mdf_marker = "ps"
                pos_tag = abbr
            elif any(k in exp_low for k in ("compare", "see ", "cross-reference", "ср.")):
                mdf_marker = "cf"
            elif any(k in exp_low for k in ("variant", "also ", "var.")):
                mdf_marker = "va"
            found[key] = AbbreviationEntry(
                abbr=abbr,
                expansion=expansion,
                mdf_marker=mdf_marker,
                pos_tag=pos_tag,
                source_page=source_page,
                source_quote=m.group(0).strip(),
                confidence=0.9,
                status=RuleStatus.OBSERVED,
            )
    return list(found.values())


def induce_dictionary_genome(
    dictionary_id: str,
    transcription_text: str = "",
    intro_text: str = "",
    languages: Optional[List[str]] = None,
    scripts: Optional[List[str]] = None,
    gloss_language_marker: str = "ge",
) -> DictionaryGenome:
    rules: List[GenomeRule] = []
    abbreviations = extract_abbreviations_from_intro(intro_text) if intro_text else []
    lines = [ln.strip() for ln in transcription_text.splitlines() if ln.strip()]

    bold_starts = [ln for ln in lines if ln.startswith("<b>")]
    bold_ratio = len(bold_starts) / max(1, len(lines))
    if bold_starts:
        rules.append(
            GenomeRule(
                rule_id="R_ENTRY_BOLD_HEADWORD",
                dimension=RuleDimension.VISUAL,
                name="Bold Headword Entry Boundary",
                description="Lines beginning with <b>...</b> mark new dictionary entries (or subentries).",
                pattern=r"^<b>([^<]+)</b>",
                action={"entry_start": True, "field": "lx"},
                status=RuleStatus.OBSERVED if bold_ratio >= 0.25 else RuleStatus.INFERRED,
                confidence=round(min(0.98, 0.55 + bold_ratio), 3),
                discovery_method="visual_pattern_induction",
                supporting_examples=bold_starts[:3],
            )
        )

    italic_pos_examples = [
        ln for ln in lines
        if re.search(r"<i>([A-Za-zА-Яа-яЁё]{1,6}\.(?:\s*[A-Za-z]{1,5}\.)?)</i>", ln)
    ]
    if italic_pos_examples:
        rules.append(
            GenomeRule(
                rule_id="R_POS_ITALIC_ABBR",
                dimension=RuleDimension.LEXICAL,
                name="Italicized Grammatical Label",
                description="Short italicized abbreviations immediately following headword represent \\ps part of speech.",
                pattern=r"<i>([A-Za-zА-Яа-яЁё]{1,6}\.(?:\s*[A-Za-z]{1,5}\.)?)</i>",
                action={"field": "ps"},
                status=RuleStatus.OBSERVED,
                confidence=0.9,
                discovery_method="lexical_pattern_induction",
                supporting_examples=italic_pos_examples[:3],
            )
        )

    numeric_dot = [ln for ln in lines if re.search(r"\b1\.\s+\S+.*\b2\.\s+\S+", ln)]
    numeric_paren = [ln for ln in lines if re.search(r"\b1\)\s+\S+.*\b2\)\s+\S+", ln)]
    sense_style = "numeric_paren" if len(numeric_paren) > len(numeric_dot) else "numeric_dot"
    if numeric_dot or numeric_paren:
        rules.append(
            GenomeRule(
                rule_id="R_SENSE_NUMBERING",
                dimension=RuleDimension.STRUCTURAL,
                name=f"Sense Numbering ({sense_style})",
                description=f"Multiple senses delimited by {sense_style} markers map to \\sn.",
                pattern=r"(?:^|\s)(\d+)[\.\)]\s+",
                action={"field": "sn", "style": sense_style},
                status=RuleStatus.OBSERVED,
                confidence=0.88,
                discovery_method="structural_pattern_induction",
                supporting_examples=(numeric_dot or numeric_paren)[:2],
            )
        )

    xref_hits = [ln for ln in lines if re.search(r"(?:<i>)?\b(?:cf\.|see|ср\.|v\.)(?:</i>)?\s+[A-ZА-ЯЁ]", ln)]
    if xref_hits:
        rules.append(
            GenomeRule(
                rule_id="R_CROSS_REFERENCE",
                dimension=RuleDimension.STRUCTURAL,
                name="Cross-Reference Marker",
                description="Cross-references introduced by cf./see/ср. map to \\cf.",
                pattern=r"(?:<i>)?\b(cf\.|see|ср\.)(?:</i>)?\s+([^\.;\n]+)",
                action={"field": "cf"},
                status=RuleStatus.OBSERVED,
                confidence=0.85,
                discovery_method="structural_pattern_induction",
                supporting_examples=xref_hits[:2],
            )
        )

    transitions = {
        "lx": ["hm", "va", "ph", "ps", "sn", "ge", "gn", "de", "se"],
        "ps": ["va", "sn", "ge", "gn", "de", "xv", "cf"],
        "sn": ["ps", "ge", "gn", "de", "xv", "cf"],
        "ge": ["xv", "sn", "cf", "nt", "se"],
        "gn": ["xv", "sn", "cf", "nt", "se", "un"],
        "xv": ["xe", "xn", "sn", "cf"],
    }
    rules.append(
        GenomeRule(
            rule_id="R_CONSTRAINT_TRANSITIONS",
            dimension=RuleDimension.CONSTRAINT,
            name="MDF Field Transition Constraints",
            description="Valid successor relationships between MDF markers (e.g., \\sn cannot start an entry).",
            status=RuleStatus.INFERRED,
            confidence=0.92,
            discovery_method="constraint_schema",
        )
    )

    return DictionaryGenome(
        genome_id=f"genome_{dictionary_id}_v1",
        dictionary_id=dictionary_id,
        version=1,
        languages=languages or [],
        scripts=scripts or [],
        abbreviations=abbreviations,
        rules=rules,
        field_transitions=transitions,
        sense_numbering_style=sense_style,
        gloss_language_marker=gloss_language_marker,
        intro_sources=["introduction_text"] if intro_text else [],
    )


def update_rule_status(
    genome: DictionaryGenome,
    rule_id: str,
    new_status: RuleStatus,
    note: Optional[str] = None,
) -> DictionaryGenome:
    """Human-in-the-loop approval/rejection/conflict update with version bump."""
    updated = genome.model_copy(deep=True)
    for r in updated.rules:
        if r.rule_id == rule_id:
            r.status = new_status
            r.version += 1
            if note and new_status == RuleStatus.CONFLICTING:
                r.contradictory_observations.append(note)
            break
    updated.version += 1
    return updated


def save_genome(genome: DictionaryGenome, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(genome.model_dump_json(indent=2), encoding="utf-8")


def load_genome(path: Path) -> DictionaryGenome:
    return DictionaryGenome.model_validate_json(path.read_text(encoding="utf-8"))
