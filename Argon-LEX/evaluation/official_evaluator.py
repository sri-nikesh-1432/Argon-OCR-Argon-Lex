"""Argon-LEX Subtask 2 Evaluation: Entry F1, MDF Fields F1, Field Order, ReadOrderError."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from shared.schemas.genome_schema import MDFDocument, Subtask2Metrics
from src.mdf.serializer import parse_mdf_text


def _norm_val(val: str) -> str:
    """ST2027-compatible normalization: tolerant of capitalization and terminal punctuation."""
    s = val.strip().lower()
    s = re.sub(r"[\.;,:\s]+$", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def _f1_multiset(gold_items: List[Tuple[str, ...]], pred_items: List[Tuple[str, ...]]) -> Tuple[float, float, float]:
    if not gold_items and not pred_items:
        return 1.0, 1.0, 1.0
    if not gold_items or not pred_items:
        return 0.0, 0.0, 0.0

    counts: Dict[Tuple[str, ...], int] = {}
    for it in gold_items:
        counts[it] = counts.get(it, 0) + 1

    tp = 0
    for it in pred_items:
        if counts.get(it, 0) > 0:
            tp += 1
            counts[it] -= 1

    prec = tp / len(pred_items)
    rec = tp / len(gold_items)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return round(f1, 4), round(prec, 4), round(rec, 4)


def evaluate_subtask2(gold_mdf: str, pred_mdf: str) -> Subtask2Metrics:
    g_doc: MDFDocument = parse_mdf_text(gold_mdf, "gold")
    p_doc: MDFDocument = parse_mdf_text(pred_mdf, "pred")

    # 1. Entry F1 (matched by normalized headword + homonym)
    g_entries = [(_norm_val(e.headword), _norm_val(e.homonym or "")) for e in g_doc.entries]
    p_entries = [(_norm_val(e.headword), _norm_val(e.homonym or "")) for e in p_doc.entries]
    e_f1, e_prec, e_rec = _f1_multiset(g_entries, p_entries)

    # 2. MDF Fields F1 (headword, marker, normalized value)
    g_fields: List[Tuple[str, ...]] = []
    for e in g_doc.entries:
        hw = _norm_val(e.headword)
        g_fields.append((hw, "lx", hw))
        for f in e.fields:
            g_fields.append((hw, f.marker.lower(), _norm_val(f.value)))

    p_fields: List[Tuple[str, ...]] = []
    for e in p_doc.entries:
        hw = _norm_val(e.headword)
        p_fields.append((hw, "lx", hw))
        for f in e.fields:
            p_fields.append((hw, f.marker.lower(), _norm_val(f.value)))

    f_f1, f_prec, f_rec = _f1_multiset(g_fields, p_fields)

    # 3. Field Order Accuracy (per matched headword, compare marker sequence)
    g_by_hw = {_norm_val(e.headword): [f.marker.lower() for f in e.fields] for e in g_doc.entries}
    p_by_hw = {_norm_val(e.headword): [f.marker.lower() for f in e.fields] for e in p_doc.entries}
    matched_hws = set(g_by_hw.keys()) & set(p_by_hw.keys())
    if matched_hws:
        exact_order = sum(1 for hw in matched_hws if g_by_hw[hw] == p_by_hw[hw])
        field_order_acc = round(exact_order / len(matched_hws), 4)
    else:
        field_order_acc = 0.0

    # 4. ReadOrderError over entry headword successor pairs
    g_hws = [_norm_val(e.headword) for e in g_doc.entries if e.headword.strip()]
    p_hws = [_norm_val(e.headword) for e in p_doc.entries if e.headword.strip()]
    if len(g_hws) <= 1:
        roe = 0.0
    else:
        g_pairs = {(g_hws[i], g_hws[i + 1]) for i in range(len(g_hws) - 1)}
        p_pairs = {(p_hws[i], p_hws[i + 1]) for i in range(len(p_hws) - 1)}
        roe = round(1.0 - (len(g_pairs & p_pairs) / max(1, len(g_pairs))), 4)

    return Subtask2Metrics(
        entry_f1=e_f1,
        entry_precision=e_prec,
        entry_recall=e_rec,
        mdf_fields_f1=f_f1,
        mdf_fields_precision=f_prec,
        mdf_fields_recall=f_rec,
        field_order_accuracy=field_order_acc,
        read_order_error=roe,
        evaluator_source="argon_local_st2027_compatible",
    )
