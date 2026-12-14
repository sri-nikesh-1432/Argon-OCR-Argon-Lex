"""Argon-LEX Grammar-Aware Parser & Rule-Based Baseline Parser."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from shared.schemas.genome_schema import DictionaryGenome, MDFDocument, MDFEntry, MDFField
from src.mdf.serializer import serialize_mdf

_TAG_RE = re.compile(r"</?(?:b|i)>")
_BOLD_HEAD_RE = re.compile(r"^\s*<b>([^<]+)</b>\s*(.*)$")
_PHONETIC_RE = re.compile(r"^\s*/([^/]{1,40})/\s*(.*)$")
_ITALIC_POS_RE = re.compile(r"^\s*<i>([^<]{1,18})</i>\s*(.*)$")
_PLAIN_POS_RE = re.compile(r"^\s*([A-Za-zА-Яа-яЁё]{1,5}\.(?:\s*[A-Za-z]{1,4}\.)?)\s+(.*)$")
_HOMONYM_RE = re.compile(r"^(.+?)\s+(\d+|[IVX]+)$")
_SENSE_SPLIT_RE = re.compile(r"(?:^|\s)(\d+)[\.\)]\s+")
_ITALIC_EXAMPLE_RE = re.compile(r"^\s*<i>([^<]+)</i>\s*(.*)$")

_BUILTIN_POS = {
    "n.", "v.", "v. tr.", "v. intr.", "vt.", "vi.", "adj.", "adv.",
    "prep.", "pron.", "conj.", "interj.", "part.", "сущ.", "гл.", "прил.", "нареч.",
}


def strip_tags(s: str) -> str:
    return _TAG_RE.sub("", s).strip()


def _extract_xrefs(text: str, xref_markers: List[str]) -> Tuple[str, List[str]]:
    """Split trailing cross-references like `<i>cf.</i> KÁR-A.` from gloss text."""
    markers_esc = "|".join(re.escape(m) for m in xref_markers)
    pat = re.compile(rf"(?:;\s*|\s+)(?:<i>)?(?:{markers_esc})(?:</i>)?\s+([^\.;\n]+)\.?$", re.IGNORECASE)
    m = pat.search(text)
    if not m:
        return text, []
    xref_val = strip_tags(m.group(1)).strip()
    cleaned = text[: m.start()].strip().rstrip(";")
    return cleaned, [xref_val] if xref_val else []


def _parse_senses_and_gloss(
    body_text: str,
    gloss_marker: str,
    xref_markers: List[str],
    line_idx: int,
    rule_ids: List[str],
) -> List[MDFField]:
    fields: List[MDFField] = []
    cleaned, xrefs = _extract_xrefs(body_text, xref_markers)

    # Check for numbered senses: 1. ... 2. ...
    matches = list(_SENSE_SPLIT_RE.finditer(cleaned))
    if len(matches) >= 2:
        for idx, m in enumerate(matches):
            sn = m.group(1)
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
            gloss = strip_tags(cleaned[start:end]).strip(" ;.")
            fields.append(
                MDFField(
                    marker="sn",
                    value=sn,
                    sense_number=sn,
                    confidence=0.9,
                    source_line_indices=[line_idx],
                    supporting_rule_ids=["R_SENSE_NUMBERING"] if "R_SENSE_NUMBERING" in rule_ids else [],
                )
            )
            if gloss:
                fields.append(
                    MDFField(
                        marker=gloss_marker,
                        value=gloss,
                        sense_number=sn,
                        confidence=0.88,
                        source_line_indices=[line_idx],
                    )
                )
    else:
        gloss = strip_tags(cleaned).strip(" .")
        if gloss:
            fields.append(
                MDFField(
                    marker=gloss_marker,
                    value=gloss,
                    confidence=0.9,
                    source_line_indices=[line_idx],
                )
            )

    for xr in xrefs:
        fields.append(
            MDFField(
                marker="cf",
                value=xr,
                confidence=0.86,
                source_line_indices=[line_idx],
                supporting_rule_ids=["R_CROSS_REFERENCE"] if "R_CROSS_REFERENCE" in rule_ids else [],
            )
        )
    return fields


def parse_transcription_to_mdf(
    transcription_text: str,
    dictionary_id: str = "dict",
    genome: Optional[DictionaryGenome] = None,
    use_genome: bool = True,
) -> MDFDocument:
    """Parse faithful transcription into structured MDF using Dictionary Genome (or baseline if use_genome=False)."""
    lines = [ln.rstrip() for ln in transcription_text.splitlines() if ln.strip()]
    active_genome = genome if (use_genome and genome is not None) else None
    gloss_marker = active_genome.gloss_language_marker if active_genome else "ge"
    xref_markers = active_genome.cross_reference_markers if active_genome else ["cf.", "see"]
    rule_ids = [r.rule_id for r in active_genome.rules] if active_genome else []

    pos_set = set(_BUILTIN_POS)
    if active_genome:
        for a in active_genome.abbreviations:
            if a.mdf_marker == "ps" or a.pos_tag:
                pos_set.add(a.abbr.lower())
                pos_set.add(a.abbr.rstrip(".").lower() + ".")

    entries: List[MDFEntry] = []
    current_entry: Optional[MDFEntry] = None

    for idx, line in enumerate(lines):
        # 1. Check for bold headword entry start
        m_head = _BOLD_HEAD_RE.match(line)
        if m_head:
            raw_hw = m_head.group(1).strip()
            rest = m_head.group(2).strip()

            # Check homonym number e.g. "KÁRA 1"
            homonym = None
            m_hm = _HOMONYM_RE.match(raw_hw)
            if m_hm and len(m_hm.group(1)) >= 2:
                raw_hw = m_hm.group(1).strip()
                homonym = m_hm.group(2).strip()

            if current_entry is not None:
                entries.append(current_entry)
            current_entry = MDFEntry(
                entry_id=f"{dictionary_id}_e{len(entries) + 1:04d}",
                headword=raw_hw,
                homonym=homonym,
                fields=[],
                confidence=0.95 if active_genome else 0.85,
                source_line_indices=[idx],
            )

            # Check phonological form /.../ immediately after headword
            m_ph = _PHONETIC_RE.match(rest)
            if m_ph:
                current_entry.fields.append(
                    MDFField(marker="ph", value=m_ph.group(1).strip(), confidence=0.9, source_line_indices=[idx])
                )
                rest = m_ph.group(2).strip()

            # Check POS immediately after headword
            m_ipos = _ITALIC_POS_RE.match(rest)
            if m_ipos and (m_ipos.group(1).strip().lower() in pos_set or len(m_ipos.group(1).strip()) <= 8):
                pos_val = m_ipos.group(1).strip()
                rest = m_ipos.group(2).strip()
                current_entry.fields.append(
                    MDFField(
                        marker="ps",
                        value=pos_val,
                        confidence=0.92,
                        source_line_indices=[idx],
                        supporting_rule_ids=["R_POS_ITALIC_ABBR"] if "R_POS_ITALIC_ABBR" in rule_ids else [],
                    )
                )
            else:
                m_ppos = _PLAIN_POS_RE.match(rest)
                if m_ppos and m_ppos.group(1).strip().lower() in pos_set:
                    pos_val = m_ppos.group(1).strip()
                    rest = m_ppos.group(2).strip()
                    current_entry.fields.append(
                        MDFField(marker="ps", value=pos_val, confidence=0.85, source_line_indices=[idx])
                    )

            if rest:
                # Check if rest contains another bold subentry on the same line (e.g. "; <b>sub</b> gloss")
                if "<b>" in rest:
                    parts = re.split(r"(<b>[^<]+</b>)", rest)
                    pre = parts[0].strip(" ;")
                    if pre:
                        current_entry.fields.extend(
                            _parse_senses_and_gloss(pre, gloss_marker, xref_markers, idx, rule_ids)
                        )
                    for j in range(1, len(parts), 2):
                        sub_hw = strip_tags(parts[j]).strip()
                        sub_body = parts[j + 1].strip(" ;") if j + 1 < len(parts) else ""
                        current_entry.fields.append(
                            MDFField(marker="se", value=sub_hw, confidence=0.85, source_line_indices=[idx])
                        )
                        if sub_body:
                            current_entry.fields.extend(
                                _parse_senses_and_gloss(sub_body, gloss_marker, xref_markers, idx, rule_ids)
                            )
                else:
                    current_entry.fields.extend(
                        _parse_senses_and_gloss(rest, gloss_marker, xref_markers, idx, rule_ids)
                    )
            continue

        # 2. Continuation line inside an active entry
        if current_entry is not None:
            current_entry.source_line_indices.append(idx)
            # Check for italic example sentence + translation: <i>Vernacular example</i> Translation.
            m_ex = _ITALIC_EXAMPLE_RE.match(line)
            if m_ex:
                xv = m_ex.group(1).strip()
                xe = strip_tags(m_ex.group(2)).strip(" .")
                current_entry.fields.append(
                    MDFField(marker="xv", value=xv, confidence=0.88, source_line_indices=[idx])
                )
                if xe:
                    current_entry.fields.append(
                        MDFField(marker="xe", value=xe, confidence=0.88, source_line_indices=[idx])
                    )
            else:
                # Continuation of previous gloss or new sense on continuation line
                cont_fields = _parse_senses_and_gloss(line, gloss_marker, xref_markers, idx, rule_ids)
                if current_entry.fields and current_entry.fields[-1].marker == gloss_marker and len(cont_fields) == 1 and cont_fields[0].marker == gloss_marker:
                    current_entry.fields[-1].value = (current_entry.fields[-1].value + " " + cont_fields[0].value).strip()
                    current_entry.fields[-1].source_line_indices.append(idx)
                else:
                    current_entry.fields.extend(cont_fields)
        else:
            # Orphan line before first entry -> preserve with uncertain=True, never discard!
            current_entry = MDFEntry(
                entry_id=f"{dictionary_id}_e{len(entries) + 1:04d}",
                headword=strip_tags(line.split()[0]) if line.split() else "",
                fields=[MDFField(marker=gloss_marker, value=strip_tags(line), confidence=0.4, uncertain=True, source_line_indices=[idx])],
                confidence=0.4,
                uncertain=True,
                source_line_indices=[idx],
            )

    if current_entry is not None:
        entries.append(current_entry)

    doc = MDFDocument(
        dictionary_id=dictionary_id,
        entries=entries,
        genome_id=active_genome.genome_id if active_genome else None,
        genome_version=active_genome.version if active_genome else None,
    )
    doc.raw_mdf = serialize_mdf(doc)
    return doc
