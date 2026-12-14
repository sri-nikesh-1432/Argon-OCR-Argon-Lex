"""Isolated subproject loader so Argon-OCR and Argon-LEX can be called without namespace collisions."""

from __future__ import annotations

import contextlib
import sys
from pathlib import Path
from typing import Dict, Iterator

_MODULE_CACHES: Dict[str, Dict[str, object]] = {}


@contextlib.contextmanager
def subproject_context(subproject_dir: Path) -> Iterator[None]:
    """Temporarily isolate `src` and `evaluation` modules to `subproject_dir`."""
    key = str(subproject_dir.resolve())
    repo_root = str(subproject_dir.resolve().parent)

    saved_path = list(sys.path)
    saved_modules: Dict[str, object] = {}
    for mod_name in list(sys.modules.keys()):
        if mod_name == "src" or mod_name.startswith("src.") or mod_name == "evaluation" or mod_name.startswith("evaluation."):
            saved_modules[mod_name] = sys.modules.pop(mod_name)

    cached = _MODULE_CACHES.get(key, {})
    sys.modules.update(cached)  # type: ignore[arg-type]

    sys.path = [key, repo_root] + [p for p in saved_path if p not in (key, repo_root)]
    try:
        yield
    finally:
        new_cache: Dict[str, object] = {}
        for mod_name in list(sys.modules.keys()):
            if mod_name == "src" or mod_name.startswith("src.") or mod_name == "evaluation" or mod_name.startswith("evaluation."):
                new_cache[mod_name] = sys.modules.pop(mod_name)
        _MODULE_CACHES[key] = new_cache
        sys.modules.update(saved_modules)  # type: ignore[arg-type]
        sys.path = saved_path
