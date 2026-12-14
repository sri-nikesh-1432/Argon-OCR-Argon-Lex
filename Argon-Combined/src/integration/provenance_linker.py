"""End-to-End Provenance Linker: PDF BoundingBox -> Transcription Line -> MDF Field."""

from __future__ import annotations

from typing import Dict, List

from shared.schemas.genome_schema import MDFDocument
from shared.schemas.provenance_schema import ProvenanceLink
from shared.schemas.transcription_schema import DocumentTranscription, TextLine


def build_provenance_links(
    transcription: DocumentTranscription,
    mdf_doc: MDFDocument,
) -> List[ProvenanceLink]:
    """Map every MDF field back to its supporting transcription line and PDF bounding box."""
    flat_lines: List[TextLine] = []
    for page in transcription.pages:
        for ln in page.lines:
            if ln.marked_text:
                flat_lines.append(ln)

    links: List[ProvenanceLink] = []
    counter = 0
    for entry in mdf_doc.entries:
        # Headword link
        if entry.source_line_indices:
            li = entry.source_line_indices[0]
            ln = flat_lines[li] if 0 <= li < len(flat_lines) else None
            cands = [c.text for sp in ln.spans for c in sp.candidates] if ln else []
            counter += 1
            links.append(
                ProvenanceLink(
                    provenance_id=f"prov_{counter:05d}",
                    document_id=transcription.document_id,
                    page_number=ln.page_number if ln else 1,
                    line_id=ln.line_id if ln else None,
                    line_index=li,
                    bbox=ln.bbox if ln else None,
                    selected_transcription=ln.marked_text if ln else "",
                    candidates=cands[:5],
                    mdf_entry_id=entry.entry_id,
                    mdf_marker="lx",
                    mdf_value=entry.headword,
                    supporting_rule_ids=["R_ENTRY_BOLD_HEADWORD"],
                    confidence=entry.confidence,
                    uncertain=entry.uncertain,
                )
            )
        for fld in entry.fields:
            li = fld.source_line_indices[0] if fld.source_line_indices else None
            ln = flat_lines[li] if (li is not None and 0 <= li < len(flat_lines)) else None
            cands = [c.text for sp in ln.spans for c in sp.candidates] if ln else []
            counter += 1
            links.append(
                ProvenanceLink(
                    provenance_id=f"prov_{counter:05d}",
                    document_id=transcription.document_id,
                    page_number=ln.page_number if ln else 1,
                    line_id=ln.line_id if ln else None,
                    line_index=li,
                    bbox=ln.bbox if ln else None,
                    selected_transcription=ln.marked_text if ln else "",
                    candidates=cands[:5],
                    mdf_entry_id=entry.entry_id,
                    mdf_marker=fld.marker,
                    mdf_value=fld.value,
                    supporting_rule_ids=fld.supporting_rule_ids,
                    confidence=fld.confidence,
                    uncertain=fld.uncertain,
                )
            )
    return links
