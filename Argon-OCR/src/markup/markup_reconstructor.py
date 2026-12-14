"""Argon-OCR Markup Reconstructor: faithful <b> and <i> span reconstruction."""

from __future__ import annotations

from typing import List
from shared.schemas.transcription_schema import TextSpan


def reconstruct_line_markup(spans: List[TextSpan]) -> str:
    """Reconstruct faithful <b> and <i> markup for a line, merging adjacent matching tags."""
    if not spans:
        return ""

    groups: List[tuple[bool, bool, str]] = []
    for sp in spans:
        if not sp.text:
            continue
        style = (sp.is_bold, sp.is_italic)
        if groups and (groups[-1][0], groups[-1][1]) == style:
            groups[-1] = (style[0], style[1], groups[-1][2] + sp.text)
        else:
            groups.append((style[0], style[1], sp.text))

    parts: List[str] = []
    for is_bold, is_italic, txt in groups:
        lead = txt[: len(txt) - len(txt.lstrip())]
        trail = txt[len(txt.rstrip()) :]
        core = txt.strip()
        if not core:
            parts.append(txt)
            continue
        tagged = core
        if is_italic:
            tagged = f"<i>{tagged}</i>"
        if is_bold:
            tagged = f"<b>{tagged}</b>"
        parts.append(f"{lead}{tagged}{trail}")

    return "".join(parts).strip()
