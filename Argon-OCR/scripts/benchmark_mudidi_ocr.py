"""Benchmark Argon-OCR (Subtask 1) across real Davidsamuel101/MUDIDI dictionary pages."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List

_OCR_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _OCR_ROOT.parent
for _p in (str(_REPO_ROOT), str(_OCR_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask1  # noqa: E402
from src.pipeline.ocr_orchestrator import transcribe_pdf  # noqa: E402


def benchmark_mudidi_subtask1(
    mudidi_dir: Path,
    out_dir: Path,
    max_dicts: int = 30,
    ocr_backend: str = "auto",
) -> List[Dict]:
    dicts_root = mudidi_dir / "dictionaries"
    if not dicts_root.exists():
        raise FileNotFoundError(f"MUDIDI dictionaries directory not found: {dicts_root}")

    out_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict] = []

    for dict_dir in sorted(dicts_root.iterdir())[:max_dicts]:
        if not dict_dir.is_dir():
            continue
        pages_dir = dict_dir / "Dictionary pages"
        gold_dir = dict_dir / "Stage 1 Gold OCR"
        if not pages_dir.exists() or not gold_dir.exists():
            continue

        for pdf_file in sorted(pages_dir.glob("page_*.pdf")):
            stem = pdf_file.stem  # e.g. page_352
            gold_flat = gold_dir / stem / f"{stem}_stage1_GOLD_flat.txt"
            if not gold_flat.exists():
                continue

            gold_text = gold_flat.read_text(encoding="utf-8")
            res = transcribe_pdf(
                pdf_path=pdf_file,
                render_dir=out_dir / "rendered" / dict_dir.name,
                ocr_backend=ocr_backend,
            )
            metrics = evaluate_subtask1(gold_text, res.full_text)
            backend_used = res.pages[0].backend_used if res.pages else "none"
            page_type = res.pages[0].page_type.value if res.pages else "empty"

            rows.append({
                "dictionary": dict_dir.name,
                "page": stem,
                "page_type": page_type,
                "backend": backend_used,
                "gcer": metrics.gcer,
                "wer": metrics.wer,
                "markup_f1": metrics.markup_f1,
                "read_order_error": metrics.read_order_error,
                "runtime_s": res.runtime_seconds,
            })

    (out_dir / "mudidi_subtask1_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    if rows:
        with (out_dir / "mudidi_subtask1_results.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return rows


if __name__ == "__main__":
    results = benchmark_mudidi_subtask1(
        _REPO_ROOT / "data" / "mudidi",
        _OCR_ROOT / "experiments" / "results",
        max_dicts=10,
    )
    print(f"Evaluated {len(results)} MUDIDI pages.")
    for r in results[:15]:
        print(
            f"{r['dictionary']:22s} | {r['page']:10s} | {r['backend']:18s} | "
            f"GCER={r['gcer']:.4f} | WER={r['wer']:.4f} | MarkupF1={r['markup_f1']:.4f}"
        )
