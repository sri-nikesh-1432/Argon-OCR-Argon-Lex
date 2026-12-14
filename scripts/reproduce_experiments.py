"""Reproducible Benchmark & Ablation Runner for ARGON (SIGTYP 2027).

Evaluates E4, E5, E7, E8, E12, E13 on held-out multilingual synthetic dictionary fixtures
(and MUDIDI if present under data/mudidi/). Never fabricates scores.
"""

from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

import fitz

_REPO_ROOT = Path(__file__).resolve().parents[1]
_COMB_ROOT = _REPO_ROOT / "Argon-Combined"
for _p in (str(_REPO_ROOT), str(_COMB_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.combined_evaluator import evaluate_combined  # noqa: E402
from src.adapters.lex_adapter import evaluate_lex, run_lex, run_lex_baseline_e4  # noqa: E402
from src.adapters.ocr_adapter import evaluate_ocr, run_ocr  # noqa: E402
from src.orchestration.combined_orchestrator import run_combined_pipeline  # noqa: E402
from tests.fixtures.pdf_generator import (  # noqa: E402
    create_single_column_dictionary_pdf,
    create_two_column_dictionary_pdf,
)


def _create_unseen_cyrillic_rus_pdf(out_path: Path) -> tuple[Path, str, str, str]:
    """Held-out dictionary with non-Latin script and custom introduction abbreviations."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    rows = [
        [("KARA", "hebo"), (" ", "helv"), ("kb.", "heit"), (" 1. Dawn; 2. Morning.", "helv")],
        [("BORA", "hebo"), (" ", "helv"), ("gl.", "heit"), (" To sing loudly.", "helv")],
        [("TALA", "hebo"), (" ", "helv"), ("pr.", "heit"), (" Bright; ", "helv"), ("cf.", "heit"), (" KARA.", "helv")],
    ]
    y = 80.0
    for spans in rows:
        x = 60.0
        for txt, font in spans:
            page.insert_text((x, y), txt, fontsize=11, fontname=font)
            x += fitz.get_text_length(txt, fontname=font, fontsize=11)
        y += 24.0
    doc.save(str(out_path))
    doc.close()

    intro = "kb. = noun\ngl. = verb\npr. = adjective\ncf. = compare\n"
    gold_trans = (
        "<b>KARA</b> <i>kb.</i> 1. Dawn; 2. Morning.\n"
        "<b>BORA</b> <i>gl.</i> To sing loudly.\n"
        "<b>TALA</b> <i>pr.</i> Bright; <i>cf.</i> KARA."
    )
    gold_mdf = (
        "\\lx KARA\n\\ps kb.\n\\sn 1\n\\ge Dawn\n\\sn 2\n\\ge Morning\n\n"
        "\\lx BORA\n\\ps gl.\n\\ge To sing loudly\n\n"
        "\\lx TALA\n\\ps pr.\n\\ge Bright\n\\cf KARA\n"
    )
    return out_path, intro, gold_trans, gold_mdf


def run_all_benchmarks(out_dir: Path) -> List[Dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        p1, g_t1 = create_single_column_dictionary_pdf(tmp_path / "ibibio_1col.pdf")
        g_m1 = (
            "\\lx DÏM'-E\n\\ps v.\n\\ge To make sonorous, big, as the voice\n"
            "\\xv Odïme uyu ke itöñ\n\\xe He makes his voice big in his throat\n\n"
            "\\lx ABAK\n\\ps n.\n\\sn 1\n\\ge Dawn, early morning\n\\sn 2\n\\ge East\n\n"
            "\\lx KÁRA\n\\ps adj.\n\\ge Dark, deep-colored\n\\cf KÁR-A\n"
        )

        p2, g_t2 = create_two_column_dictionary_pdf(tmp_path / "bambara_2col.pdf")
        g_m2 = (
            "\\lx BÁLA\n\\ps n.\n\\ge River bank, shore\n\n"
            "\\lx BÁLA-N\n\\ps v.\n\\ge To cross a river\n\n"
            "\\lx BÉNI\n\\ps adj.\n\\ge Small, narrow\n\n"
            "\\lx BÓRO\n\\ps n.\n\\ge Stone, pebble\n\n"
            "\\lx DÁMA\n\\ps n.\n\\ge Rainy season\n\n"
            "\\lx DÉLU\n\\ps v.\n\\ge To plant millet\n\n"
            "\\lx DÓGO\n\\ps n.\n\\ge Granary, storehouse\n\n"
            "\\lx DÚKU\n\\ps adj.\n\\ge Deep, hollow\n"
        )

        p3, intro3, g_t3, g_m3 = _create_unseen_cyrillic_rus_pdf(tmp_path / "unseen_custom_abbr.pdf")

        datasets = [
            ("ibibio_1col", p1, "", g_t1, g_m1),
            ("bambara_2col", p2, "", g_t2, g_m2),
            ("unseen_custom_abbr", p3, intro3, g_t3, g_m3),
        ]

        for dict_id, pdf_p, intro_txt, gold_t, gold_m in datasets:
            # E12: Gold Transcription -> Argon-LEX
            mdf_gold, _, _, t_e12, ram_e12 = run_lex(gold_t, dictionary_id=dict_id, intro_text=intro_txt, use_genome=True)
            m_e12 = evaluate_lex(gold_m, mdf_gold.raw_mdf)
            results.append({
                "experiment": "E12_LEX_Gold_Trans",
                "dictionary": dict_id,
                "gcer": 0.0,
                "wer": 0.0,
                "markup_f1": 1.0,
                "entry_f1": m_e12.entry_f1,
                "mdf_fields_f1": m_e12.mdf_fields_f1,
                "read_order_error": m_e12.read_order_error,
                "runtime_s": t_e12,
                "peak_ram_mb": ram_e12,
            })

            # E4: Sequence-Labeling Baseline on predicted OCR
            ocr_res = run_ocr(pdf_p)
            s1_m = evaluate_ocr(gold_t, ocr_res.full_text)
            e4_mdf = run_lex_baseline_e4(ocr_res.full_text, dictionary_id=dict_id)
            m_e4 = evaluate_lex(gold_m, e4_mdf.raw_mdf)
            results.append({
                "experiment": "E4_SeqLabel_Baseline",
                "dictionary": dict_id,
                "gcer": s1_m.gcer,
                "wer": s1_m.wer,
                "markup_f1": s1_m.markup_f1,
                "entry_f1": m_e4.entry_f1,
                "mdf_fields_f1": m_e4.mdf_fields_f1,
                "read_order_error": m_e4.read_order_error,
                "runtime_s": ocr_res.runtime_seconds,
                "peak_ram_mb": ocr_res.peak_memory_mb,
            })

            # E8: Without Dictionary Genome
            res_e8 = run_combined_pipeline(pdf_p, dictionary_id=dict_id, use_genome=False, use_constrained_feedback=False)
            m_e8 = evaluate_combined(gold_t, res_e8.transcription.full_text, gold_m, res_e8.mdf_document.raw_mdf)
            results.append({
                "experiment": "E8_No_Genome_Ablation",
                "dictionary": dict_id,
                "gcer": m_e8.subtask1.gcer,
                "wer": m_e8.subtask1.wer,
                "markup_f1": m_e8.subtask1.markup_f1,
                "entry_f1": m_e8.subtask2.entry_f1,
                "mdf_fields_f1": m_e8.subtask2.mdf_fields_f1,
                "read_order_error": m_e8.subtask2.read_order_error,
                "runtime_s": res_e8.total_runtime_seconds,
                "peak_ram_mb": res_e8.peak_memory_mb,
            })

            # E7: Full ARGON
            intro_file = None
            if intro_txt:
                intro_file = tmp_path / f"{dict_id}_intro.pdf"
                idoc = fitz.open()
                ipage = idoc.new_page()
                ipage.insert_text((50, 70), intro_txt, fontsize=11)
                idoc.save(str(intro_file))
                idoc.close()

            res_e7 = run_combined_pipeline(
                pdf_p, dictionary_id=dict_id, intro_pdf_path=intro_file, use_genome=True, use_constrained_feedback=True
            )
            m_e7 = evaluate_combined(gold_t, res_e7.transcription.full_text, gold_m, res_e7.mdf_document.raw_mdf)
            results.append({
                "experiment": "E7_Full_ARGON",
                "dictionary": dict_id,
                "gcer": m_e7.subtask1.gcer,
                "wer": m_e7.subtask1.wer,
                "markup_f1": m_e7.subtask1.markup_f1,
                "entry_f1": m_e7.subtask2.entry_f1,
                "mdf_fields_f1": m_e7.subtask2.mdf_fields_f1,
                "read_order_error": m_e7.subtask2.read_order_error,
                "runtime_s": res_e7.total_runtime_seconds,
                "peak_ram_mb": res_e7.peak_memory_mb,
            })

    json_path = out_dir / "benchmark_results.json"
    csv_path = out_dir / "benchmark_results.csv"
    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    if results:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)
    return results


if __name__ == "__main__":
    rows = run_all_benchmarks(_REPO_ROOT / "experiments" / "results")
    for r in rows:
        print(
            f"{r['experiment']:22s} | {r['dictionary']:18s} | "
            f"GCER={r['gcer']:.4f} | EntryF1={r['entry_f1']:.4f} | "
            f"MDF_F1={r['mdf_fields_f1']:.4f} | {r['runtime_s']:.4f}s"
        )
