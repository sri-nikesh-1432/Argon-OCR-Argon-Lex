"""Argon-LEX MDF Serializer & Reader."""

from __future__ import annotations

import re
from typing import List, Optional, Set

from shared.schemas.genome_schema import MDFDocument, MDFEntry, MDFField

SUPPORTED_MDF_MARKERS: Set[str] = {
    "lx", "hm", "ph", "lc", "va", "ps", "pn", "sn",
    "ge", "gn", "gr", "de", "dn", "dv",
    "xv", "xe", "xn", "cf", "se", "et", "mr", "lt",
    "nt", "un", "rf", "sy", "an", "bb", "dt",
}

MDF_LINE_RE = re.compile(r"^\\([a-zA-Z]{1,4})(?:\s+(.*))?$")


def serialize_mdf(doc: MDFDocument) -> str:
    """Serialize MDFDocument into official backslash-marker MDF text."""
    blocks: List[str] = []
    for entry in doc.entries:
        lines: List[str] = [f"\\lx {entry.headword}"]
        if entry.homonym:
            lines.append(f"\\hm {entry.homonym}")
        for fld in entry.fields:
            if fld.marker == "lx" and fld.value == entry.headword:
                continue
            val = fld.value.strip()
            lines.append(f"\\{fld.marker} {val}" if val else f"\\{fld.marker}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def parse_mdf_text(mdf_text: str, dictionary_id: str = "unknown") -> MDFDocument:
    """Parse raw MDF text into structured MDFDocument."""
    entries: List[MDFEntry] = []
    current_entry: Optional[MDFEntry] = None
    last_field: Optional[MDFField] = None

    for raw_line in mdf_text.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        m = MDF_LINE_RE.match(line)
        if m:
            marker = m.group(1).lower()
            value = (m.group(2) or "").strip()
            if marker == "lx":
                if current_entry is not None:
                    entries.append(current_entry)
                current_entry = MDFEntry(
                    entry_id=f"{dictionary_id}_e{len(entries) + 1:04d}",
                    headword=value,
                    fields=[],
                )
                last_field = None
            else:
                if current_entry is None:
                    current_entry = MDFEntry(
                        entry_id=f"{dictionary_id}_e{len(entries) + 1:04d}",
                        headword="",
                        fields=[],
                        uncertain=True,
                    )
                if marker == "hm" and not current_entry.homonym:
                    current_entry.homonym = value
                fld = MDFField(marker=marker, value=value)
                current_entry.fields.append(fld)
                last_field = fld
        else:
            if last_field is not None:
                last_field.value = (last_field.value + " " + line.strip()).strip()
            elif current_entry is not None and current_entry.headword:
                current_entry.headword = (current_entry.headword + " " + line.strip()).strip()

    if current_entry is not None:
        entries.append(current_entry)

    return MDFDocument(dictionary_id=dictionary_id, entries=entries, raw_mdf=mdf_text)
