"""End-to-end integration tests for Argon-Combined."""

from __future__ import annotations

import sys
from pathlib import Path

_COMB_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _COMB_ROOT.parent
for _p in (str(_REPO_ROOT), str(_COMB_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.combined_evaluator import evaluate_combined  # noqa: E402
from shared.schemas.provenance_schema import HumanCorrection  # noqa: E402
from src.integration.correction_refiner import apply_rule_proposal, propose_rule_from_corrections  # noqa: E402
from src.orchestration.combined_orchestrator import run_combined_pipeline  # noqa: E402
from tests.fixtures.pdf_generator import create_single_column_dictionary_pdf  # noqa: E402


def test_end_to_end_combined_pipeline_and_provenance(tmp_path: Path) -> None:
    pdf_path, gold_trans = create_single_column_dictionary_pdf(tmp_path / "dict.pdf")
    gold_mdf = (
        "\\lx DÏM'-E\n"
        "\\ps v.\n"
        "\\ge To make sonorous, big, as the voice\n"
        "\\xv Odïme uyu ke itöñ\n"
        "\\xe He makes his voice big in his throat\n\n"
        "\\lx ABAK\n"
        "\\ps n.\n"
        "\\sn 1\n"
        "\\ge Dawn, early morning\n"
        "\\sn 2\n"
        "\\ge East\n\n"
        "\\lx KÁRA\n"
        "\\ps adj.\n"
        "\\ge Dark, deep-colored\n"
        "\\cf KÁR-A\n"
    )

    res = run_combined_pipeline(pdf_path=pdf_path, dictionary_id="ibibio_test")
    assert res.validation.valid is True
    assert res.validation.num_entries == 3
    assert len(res.provenance_links) > 0
    assert all(p.bbox is not None for p in res.provenance_links)

    metrics = evaluate_combined(gold_trans, res.transcription.full_text, gold_mdf, res.mdf_document.raw_mdf)
    assert metrics.subtask1.gcer == 0.0
    assert metrics.subtask2.entry_f1 == 1.0
    assert metrics.subtask2.mdf_fields_f1 == 1.0


def test_correction_driven_grammar_refinement(tmp_path: Path) -> None:
    pdf_path, _ = create_single_column_dictionary_pdf(tmp_path / "dict.pdf")
    res = run_combined_pipeline(pdf_path=pdf_path, dictionary_id="corr_test")

    corrections = [
        HumanCorrection(
            correction_id="c1",
            dictionary_id="corr_test",
            target_type="mdf_field",
            target_id="f1",
            original_value="\\ge part. only",
            corrected_value="\\ps part.",
        ),
        HumanCorrection(
            correction_id="c2",
            dictionary_id="corr_test",
            target_type="mdf_field",
            target_id="f2",
            original_value="\\ge part. also",
            corrected_value="\\ps part.",
        ),
    ]
    proposals = propose_rule_from_corrections(
        dictionary_id="corr_test",
        corrections=corrections,
        transcription_text=res.transcription.full_text + "\n<b>TA</b> part. only\n",
        genome=res.genome,
    )
    assert len(proposals) == 1
    assert proposals[0].affected_line_count == 1
    updated_genome = apply_rule_proposal(res.genome, proposals[0], approve=True)
    assert updated_genome.version == res.genome.version + 1
