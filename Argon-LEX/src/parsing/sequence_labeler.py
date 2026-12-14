"""Argon-LEX Sequence Labeling Baseline (TF-IDF + LogisticRegression) for E4 comparison."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from shared.schemas.genome_schema import MDFDocument, MDFEntry, MDFField
from src.mdf.serializer import serialize_mdf

_TAG_RE = re.compile(r"</?(?:b|i)>")


class SequenceLabelingBaseline:
    """Lightweight CPU-friendly line-level lexicographic role classifier (E4 baseline)."""

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), analyzer="char_wb", min_df=1)
        self.clf = LogisticRegression(max_iter=500, random_state=42)
        self.is_trained = False

    def fit(self, labeled_lines: List[Tuple[str, str]]) -> None:
        """Fit on (line_text, role_label) pairs where role_label in {'ENTRY_START', 'EXAMPLE', 'CONTINUATION'}."""
        texts = [t for t, _ in labeled_lines]
        labels = [lbl for _, lbl in labeled_lines]
        if len(set(labels)) < 2:
            return
        X = self.vectorizer.fit_transform(texts)
        self.clf.fit(X, labels)
        self.is_trained = True

    def predict_line_role(self, line: str) -> str:
        if not self.is_trained:
            if line.strip().startswith("<b>"):
                return "ENTRY_START"
            if line.strip().startswith("<i>"):
                return "EXAMPLE"
            return "CONTINUATION"
        X = self.vectorizer.transform([line])
        return str(self.clf.predict(X)[0])

    def parse(self, transcription_text: str, dictionary_id: str = "e4_baseline") -> MDFDocument:
        lines = [ln.strip() for ln in transcription_text.splitlines() if ln.strip()]
        entries: List[MDFEntry] = []
        current: Optional[MDFEntry] = None

        for idx, line in enumerate(lines):
            role = self.predict_line_role(line)
            plain = _TAG_RE.sub("", line).strip()
            if role == "ENTRY_START" or current is None:
                if current is not None:
                    entries.append(current)
                parts = plain.split(None, 1)
                hw = parts[0] if parts else plain
                rest = parts[1] if len(parts) > 1 else ""
                fields: List[MDFField] = []
                if rest:
                    fields.append(MDFField(marker="ge", value=rest.strip(" ."), source_line_indices=[idx]))
                current = MDFEntry(
                    entry_id=f"{dictionary_id}_e{len(entries)+1:04d}",
                    headword=hw,
                    fields=fields,
                    confidence=0.7,
                    source_line_indices=[idx],
                )
            elif role == "EXAMPLE":
                current.fields.append(MDFField(marker="xv", value=plain, source_line_indices=[idx]))
            else:
                current.fields.append(MDFField(marker="ge", value=plain, source_line_indices=[idx]))

        if current is not None:
            entries.append(current)

        doc = MDFDocument(dictionary_id=dictionary_id, entries=entries)
        doc.raw_mdf = serialize_mdf(doc)
        return doc
