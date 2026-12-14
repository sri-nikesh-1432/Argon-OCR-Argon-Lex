"""Train and evaluate Argon-LEX models on Davidsamuel101/MUDIDI with dictionary-level holdouts."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

_LEX_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _LEX_ROOT.parent
for _p in (str(_REPO_ROOT), str(_LEX_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask2  # noqa: E402
from src.mdf.serializer import parse_mdf_text  # noqa: E402
from src.parsing.sequence_labeler import SequenceLabelingBaseline  # noqa: E402
from src.pipeline.lex_orchestrator import run_lex_pipeline  # noqa: E402


def collect_mudidi_stage2_pairs(mudidi_dir: Path) -> List[Dict]:
    """Collect (dictionary, page, gold_transcription, gold_mdf, cheat_sheet) from local MUDIDI."""
    dicts_root = mudidi_dir / "dictionaries"
    pairs: List[Dict] = []
    if not dicts_root.exists():
        return pairs

    for dict_dir in sorted(dicts_root.iterdir()):
        if not dict_dir.is_dir():
            continue
        stage2_dir = dict_dir / "Stage 2 MDF file"
        if not stage2_dir.exists():
            continue

        guide_file = dict_dir / "Stage 2 Gold Cheat Sheet" / "mdf_parsing_guide.json"
        guide_text = guide_file.read_text(encoding="utf-8") if guide_file.exists() else ""

        for mdf_file in sorted(stage2_dir.rglob("*.mdf.txt")):
            stem = mdf_file.name.replace(".mdf.txt", "")
            flat_file = dict_dir / "Stage 1 Gold OCR" / stem / f"{stem}_stage1_GOLD_flat.txt"
            if not flat_file.exists():
                continue
            pairs.append({
                "dictionary_id": dict_dir.name,
                "page": stem,
                "transcription": flat_file.read_text(encoding="utf-8"),
                "gold_mdf": mdf_file.read_text(encoding="utf-8"),
                "guide_text": guide_text,
            })
    return pairs


def train_and_eval_mudidi(mudidi_dir: Path, out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    pairs = collect_mudidi_stage2_pairs(mudidi_dir)
    if not pairs:
        return {"status": "no_stage2_pairs_found", "count": 0}

    dict_ids = sorted({p["dictionary_id"] for p in pairs})
    split_idx = max(1, int(len(dict_ids) * 0.7)) if len(dict_ids) > 1 else 1
    train_dicts = set(dict_ids[:split_idx])
    test_dicts = set(dict_ids[split_idx:]) if len(dict_ids) > 1 else set(dict_ids)

    train_pairs = [p for p in pairs if p["dictionary_id"] in train_dicts]
    test_pairs = [p for p in pairs if p["dictionary_id"] in test_dicts]

    labeled_lines: List[Tuple[str, str]] = []
    for p in train_pairs:
        doc = parse_mdf_text(p["gold_mdf"], p["dictionary_id"])
        hws = {e.headword.strip() for e in doc.entries if e.headword.strip()}
        for ln in p["transcription"].splitlines():
            s = ln.strip()
            if not s:
                continue
            if s.startswith("<b>") or any(s.startswith(hw) for hw in hws):
                labeled_lines.append((s, "ENTRY_START"))
            elif s.startswith("<i>"):
                labeled_lines.append((s, "EXAMPLE"))
            else:
                labeled_lines.append((s, "CONTINUATION"))

    seq_model = SequenceLabelingBaseline()
    seq_model.fit(labeled_lines)

    eval_rows: List[Dict] = []
    for p in test_pairs:
        e4_doc = seq_model.parse(p["transcription"], dictionary_id=p["dictionary_id"])
        m_e4 = evaluate_subtask2(p["gold_mdf"], e4_doc.raw_mdf)

        lex_doc, _, val, elapsed, _ = run_lex_pipeline(
            p["transcription"], dictionary_id=p["dictionary_id"], use_genome=True
        )
        m_lex = evaluate_subtask2(p["gold_mdf"], lex_doc.raw_mdf)

        eval_rows.append({
            "dictionary": p["dictionary_id"],
            "page": p["page"],
            "e4_entry_f1": m_e4.entry_f1,
            "e4_mdf_fields_f1": m_e4.mdf_fields_f1,
            "argon_lex_entry_f1": m_lex.entry_f1,
            "argon_lex_mdf_fields_f1": m_lex.mdf_fields_f1,
            "argon_lex_valid_mdf": val.valid,
            "runtime_s": elapsed,
        })

    summary = {
        "train_dictionaries": sorted(train_dicts),
        "test_dictionaries": sorted(test_dicts),
        "num_train_pages": len(train_pairs),
        "num_test_pages": len(test_pairs),
        "results": eval_rows,
    }
    (out_dir / "mudidi_subtask2_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = train_and_eval_mudidi(_REPO_ROOT / "data" / "mudidi", _LEX_ROOT / "experiments" / "results")
    print(json.dumps(res, indent=2))
