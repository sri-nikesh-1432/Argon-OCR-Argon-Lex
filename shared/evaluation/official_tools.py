"""Official SIGTYP ST2027 tool wrappers (st2027-eval & st2027-check-mdf)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional


def is_official_eval_available() -> bool:
    return shutil.which("st2027-eval") is not None


def is_official_mdf_check_available() -> bool:
    return shutil.which("st2027-check-mdf") is not None


def run_official_st2027_eval(
    task: str,
    gold_dir: Path,
    pred_dir: Path,
    output_dir: Path,
) -> Optional[str]:
    """Run `st2027-eval <task> --gold ... --pred ... --output-dir ...` if installed."""
    exe = shutil.which("st2027-eval")
    if exe is None:
        return None
    output_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [exe, task, "--gold", str(gold_dir), "--pred", str(pred_dir), "--output-dir", str(output_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout + ("\n" + proc.stderr if proc.stderr else "")


def run_official_st2027_check_mdf(mdf_path: Path) -> Optional[str]:
    """Run `st2027-check-mdf <path>` if installed."""
    exe = shutil.which("st2027-check-mdf")
    if exe is None:
        return None
    proc = subprocess.run([exe, str(mdf_path)], capture_output=True, text=True, check=False)
    return proc.stdout + ("\n" + proc.stderr if proc.stderr else "")
