"""Argon-OCR Subtask 1 Evaluation: GCER, WER, Markup F1, ReadOrderError + st2027-eval adapter."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Tuple

from shared.schemas.transcription_schema import Subtask1Metrics

_TAG_RE = re.compile(r"</?(?:b|i)>")
_BOLD_SPAN_RE = re.compile(r"<b>(.*?)</b>", re.DOTALL)
_ITALIC_SPAN_RE = re.compile(r"<i>(.*?)</i>", re.DOTALL)


def strip_markup(text: str) -> str:
    return _TAG_RE.sub("", text)


def split_graphemes(text: str) -> List[str]:
    clusters: List[str] = []
    for ch in text:
        cat = unicodedata.category(ch)
        if clusters and (cat.startswith("M") or ch == "\u200d"):
            clusters[-1] += ch
        else:
            clusters.append(ch)
    return clusters


def levenshtein_seq(a: List[str], b: List[str]) -> int:
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def compute_gcer(gold: str, pred: str) -> float:
    g_seq = split_graphemes(strip_markup(gold))
    p_seq = split_graphemes(strip_markup(pred))
    if not g_seq:
        return 0.0 if not p_seq else 1.0
    return round(levenshtein_seq(g_seq, p_seq) / len(g_seq), 4)


def compute_wer(gold: str, pred: str) -> float:
    g_words = strip_markup(gold).split()
    p_words = strip_markup(pred).split()
    if not g_words:
        return 0.0 if not p_words else 1.0
    return round(levenshtein_seq(g_words, p_words) / len(g_words), 4)


def _extract_marked_tokens(text: str) -> List[Tuple[str, str]]:
    items: List[Tuple[str, str]] = []
    for m in _BOLD_SPAN_RE.finditer(text):
        for w in strip_markup(m.group(1)).split():
            items.append(("b", w))
    for m in _ITALIC_SPAN_RE.finditer(text):
        for w in strip_markup(m.group(1)).split():
            items.append(("i", w))
    return items


def compute_markup_f1(gold: str, pred: str) -> Tuple[float, float, float]:
    g_items = _extract_marked_tokens(gold)
    p_items = _extract_marked_tokens(pred)
    if not g_items and not p_items:
        return 1.0, 1.0, 1.0
    if not g_items or not p_items:
        return 0.0, 0.0, 0.0

    g_counts: Dict[Tuple[str, str], int] = {}
    for it in g_items:
        g_counts[it] = g_counts.get(it, 0) + 1

    tp = 0
    for it in p_items:
        if g_counts.get(it, 0) > 0:
            tp += 1
            g_counts[it] -= 1

    prec = tp / len(p_items)
    rec = tp / len(g_items)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return round(f1, 4), round(prec, 4), round(rec, 4)


def compute_read_order_error(gold: str, pred: str) -> float:
    g_lines = [strip_markup(ln).strip() for ln in gold.splitlines() if strip_markup(ln).strip()]
    p_lines = [strip_markup(ln).strip() for ln in pred.splitlines() if strip_markup(ln).strip()]
    if len(g_lines) <= 1:
        return 0.0
    g_pairs = {(g_lines[i], g_lines[i + 1]) for i in range(len(g_lines) - 1)}
    p_pairs = {(p_lines[i], p_lines[i + 1]) for i in range(len(p_lines) - 1)}
    if not g_pairs:
        return 0.0
    return round(1.0 - (len(g_pairs & p_pairs) / len(g_pairs)), 4)


def evaluate_subtask1(gold_text: str, pred_text: str) -> Subtask1Metrics:
    f1, prec, rec = compute_markup_f1(gold_text, pred_text)
    return Subtask1Metrics(
        gcer=compute_gcer(gold_text, pred_text),
        wer=compute_wer(gold_text, pred_text),
        markup_f1=f1,
        markup_precision=prec,
        markup_recall=rec,
        read_order_error=compute_read_order_error(gold_text, pred_text),
        evaluator_source="argon_local_st2027_compatible",
    )
