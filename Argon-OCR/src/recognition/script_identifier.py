"""Argon-OCR Script Identification: Unicode-block script & directionality detection."""

from __future__ import annotations

import unicodedata
from typing import Dict, Tuple


class ScriptIdentifier:
    """Detect primary script and text direction (LTR/RTL/MIXED) without normalizing characters."""

    @staticmethod
    def detect_script(text: str) -> Tuple[str, str]:
        counts: Dict[str, int] = {}
        rtl_chars = 0
        ltr_chars = 0

        for ch in text:
            if ch.isspace() or unicodedata.category(ch).startswith(("P", "N", "S", "M")):
                continue
            try:
                name = unicodedata.name(ch, "")
            except ValueError:
                name = ""
            bidir = unicodedata.bidirectional(ch)
            if bidir in ("R", "AL"):
                rtl_chars += 1
            elif bidir == "L":
                ltr_chars += 1

            script = "Other"
            for candidate in (
                "LATIN", "CYRILLIC", "ARABIC", "HEBREW", "DEVANAGARI", "BENGALI",
                "TAMIL", "TELUGU", "KANNADA", "MALAYALAM", "GUJARATI", "GURMUKHI",
                "THAI", "KHMER", "MYANMAR", "GREEK", "ARMENIAN", "GEORGIAN",
                "ETHIOPIC", "CJK", "HIRAGANA", "KATAKANA", "HANGUL",
            ):
                if candidate in name:
                    script = candidate.title()
                    break
            counts[script] = counts.get(script, 0) + 1

        if not counts:
            return "Unknown", "LTR"
        primary = max(counts.items(), key=lambda kv: kv[1])[0]
        if rtl_chars > 0 and ltr_chars > 0:
            direction = "MIXED"
        elif rtl_chars > ltr_chars:
            direction = "RTL"
        else:
            direction = "LTR"
        return primary, direction
