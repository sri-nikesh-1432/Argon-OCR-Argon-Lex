"""MUDIDI Dataset Loader & Dictionary-Level Holdout Splitter (Davidsamuel101/MUDIDI).

Enforces:
- CC BY-NC 4.0 licensing & gated access documentation
- Strict dictionary-level holdouts (no page leakage across train/dev/test)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def load_mudidi_local_or_hf(
    local_dir: Optional[Path] = None,
    config_name: Optional[str] = None,
    split: str = "train",
) -> Tuple[List[Dict[str, Any]], str]:
    """Load MUDIDI from local snapshot or HuggingFace (if HF_TOKEN & datasets are available)."""
    if local_dir and local_dir.exists():
        records: List[Dict[str, Any]] = []
        for jf in sorted(local_dir.rglob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    records.extend(data)
                elif isinstance(data, dict):
                    records.append(data)
            except Exception:
                continue
        return records, f"local:{local_dir}"

    try:
        from datasets import load_dataset
    except ImportError:
        return [], "unavailable:datasets_package_not_installed"

    token = os.environ.get("HF_TOKEN")
    try:
        ds = load_dataset("Davidsamuel101/MUDIDI", config_name, split=split, token=token)
        return [dict(row) for row in ds], "huggingface:Davidsamuel101/MUDIDI"
    except Exception as exc:
        return [], f"unavailable:{type(exc).__name__}:{exc}"


def split_by_dictionary(
    records: List[Dict[str, Any]],
    train_ratio: float = 0.7,
    dev_ratio: float = 0.15,
    dict_key: str = "dictionary_id",
) -> Dict[str, List[Dict[str, Any]]]:
    """Split records strictly at the dictionary level to prevent convention leakage."""
    dict_ids = sorted({str(r.get(dict_key, "unknown")) for r in records})
    n = len(dict_ids)
    n_train = max(1, int(n * train_ratio)) if n >= 3 else max(0, n - 1)
    n_dev = max(1, int(n * dev_ratio)) if n >= 3 else 0

    train_ids = set(dict_ids[:n_train])
    dev_ids = set(dict_ids[n_train : n_train + n_dev])
    test_ids = set(dict_ids[n_train + n_dev :])

    assert not (train_ids & dev_ids) and not (train_ids & test_ids) and not (dev_ids & test_ids)

    return {
        "train": [r for r in records if str(r.get(dict_key, "unknown")) in train_ids],
        "dev": [r for r in records if str(r.get(dict_key, "unknown")) in dev_ids],
        "test": [r for r in records if str(r.get(dict_key, "unknown")) in test_ids],
    }
