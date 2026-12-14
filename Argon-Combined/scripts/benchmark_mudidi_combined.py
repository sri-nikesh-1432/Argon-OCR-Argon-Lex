"""End-to-end Argon-Combined benchmark on real MUDIDI pages having PDF + Stage 1 Gold + Stage 2 Gold."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

_COMB_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _COMB_ROOT.parent
for _p in (str(_REPO_ROOT), str(_COMB_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.combined_evaluator import evaluate_combined  # noqa: E402
from src.orchestration.combined_orchestrator import run_combined_pipeline  # noqa: E402


def run_mudidi_combined(mudidi_dir: Path, out_dir: Path) -> List[Dict]:
    dicts_root = mudidi_dir / "dictionaries"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict] = []

    for dict_dir in sorted(dicts_root.iterdir()):
        if not dict_dir.is_dir():
            continue
        pages_dir = dict_dir / "Dictionary pages"
        s1_dir = dict_dir / "Stage 1 Gold OCR"
        s2_dir = dict_dir / "Stage 2 MDF file"
        if not (pages_dir.exists() and s1_dir.exists() and s2_dir.exists()):
            continue

        for pdf_file in sorted(pages_dir.glob("page_*.pdf")):
            stem = pdf_file.stem
            gold_s1 = s1_dir / stem / f"{stem}_stage1_GOLD_flat.txt"
            gold_s2 = s2_dir / stem / f"{stem}.mdf.txt"
            if not (gold_s1.exists() and gold_s2.exists()):
                continue

            res = run_combined_pipeline(
                pdf_path=pdf_file,
                dictionary_id=dict_dir.name,
                render_dir=out_dir / "rendered" / dict_dir.name,
            )
            m = evaluate_combined(
                gold_s1.read_text(encoding="utf-8"),
                res.transcription.full_text,
                gold_s2.read_text(encoding="utf-8"),
                res.mdf_document.raw_mdf,
            )
            rows.append({
                "dictionary": dict_dir.name,
                "page": stem,
                "gcer": m.subtask1.gcer,
                "wer": m.subtask1.wer,
                "markup_f1": m.subtask1.markup_f1,
                "entry_f1": m.subtask2.entry_f1,
                "mdf_fields_f1": m.subtask2.mdf_fields_f1,
                "mdf_valid": res.validation.valid,
                "provenance_links": len(res.provenance_links),
                "runtime_s": res.total_runtime_seconds,
            })

    (out_dir / "mudidi_combined_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return rows


if __name__ == "__main__":
    res = run_mudidi_combined(_REPO_ROOT / "data" / "mudidi", _COMB_ROOT / "experiments" / "results")
    print(json.dumps(res, indent=2))
