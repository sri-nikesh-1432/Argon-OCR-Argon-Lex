"""Argon-LEX MDF Validator + official st2027-check-mdf adapter."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from shared.evaluation.official_tools import run_official_st2027_check_mdf
from shared.schemas.genome_schema import MDFValidationIssue, MDFValidationReport
from src.mdf.serializer import MDF_LINE_RE, SUPPORTED_MDF_MARKERS


def validate_mdf(mdf_text: str) -> MDFValidationReport:
    issues: List[MDFValidationIssue] = []
    lines = mdf_text.splitlines()
    entry_idx = 0
    num_fields = 0
    seen_lx = False
    last_marker: Optional[str] = None

    for line_no, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s:
            last_marker = None
            continue
        m = MDF_LINE_RE.match(s)
        if not m:
            if not seen_lx:
                issues.append(
                    MDFValidationIssue(
                        severity="error",
                        line_number=line_no,
                        entry_index=entry_idx,
                        marker="",
                        message="Text appears before first \\lx headword marker.",
                    )
                )
            continue

        marker = m.group(1).lower()
        value = (m.group(2) or "").strip()
        num_fields += 1

        if marker not in SUPPORTED_MDF_MARKERS:
            issues.append(
                MDFValidationIssue(
                    severity="warning",
                    line_number=line_no,
                    entry_index=entry_idx,
                    marker=marker,
                    message=f"Unsupported or non-standard MDF marker '\\{marker}'.",
                )
            )

        if marker == "lx":
            entry_idx += 1
            seen_lx = True
            if not value:
                issues.append(
                    MDFValidationIssue(
                        severity="error",
                        line_number=line_no,
                        entry_index=entry_idx,
                        marker="lx",
                        message="Empty \\lx headword.",
                    )
                )
        elif not seen_lx:
            issues.append(
                MDFValidationIssue(
                    severity="error",
                    line_number=line_no,
                    entry_index=0,
                    marker=marker,
                    message=f"Field '\\{marker}' appears before any \\lx entry.",
                )
            )
        elif not value and marker not in ("sn",):
            issues.append(
                MDFValidationIssue(
                    severity="warning",
                    line_number=line_no,
                    entry_index=entry_idx,
                    marker=marker,
                    message=f"Empty value for field '\\{marker}'.",
                )
            )

        if marker in ("xe", "xn") and last_marker not in ("xv", "xe", "xn"):
            issues.append(
                MDFValidationIssue(
                    severity="warning",
                    line_number=line_no,
                    entry_index=entry_idx,
                    marker=marker,
                    message=f"Example translation '\\{marker}' without preceding '\\xv'.",
                )
            )
        last_marker = marker

    has_errors = any(iss.severity == "error" for iss in issues)
    return MDFValidationReport(
        valid=not has_errors and entry_idx > 0,
        num_entries=entry_idx,
        num_fields=num_fields,
        issues=issues,
        validator_source="argon_local_st2027_compatible",
    )


def validate_mdf_file(mdf_path: Path) -> tuple[MDFValidationReport, Optional[str]]:
    report = validate_mdf(mdf_path.read_text(encoding="utf-8"))
    official_out = run_official_st2027_check_mdf(mdf_path)
    return report, official_out
