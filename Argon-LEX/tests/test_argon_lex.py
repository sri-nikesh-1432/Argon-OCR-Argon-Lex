"""Independent tests for Argon-LEX (Subtask 2: Dictionary Genome, MDF Parsing, Validation)."""

from __future__ import annotations

import sys
from pathlib import Path

_LEX_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _LEX_ROOT.parent
for _p in (str(_REPO_ROOT), str(_LEX_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from evaluation.official_evaluator import evaluate_subtask2  # noqa: E402
from shared.schemas.genome_schema import RuleStatus  # noqa: E402
from src.dictionary_genome.genome_builder import (  # noqa: E402
    extract_abbreviations_from_intro,
    induce_dictionary_genome,
    update_rule_status,
)
from src.mdf.validator import validate_mdf  # noqa: E402
from src.pipeline.lex_orchestrator import run_lex_pipeline  # noqa: E402


def test_intro_abbreviation_extraction_and_genome_induction() -> None:
    intro = """
    ABBREVIATIONS USED IN THIS DICTIONARY
    n. = noun
    v. tr. — transitive verb
    adj. : adjective
    cf. = compare
    """
    abbrs = extract_abbreviations_from_intro(intro, source_page=2)
    abbr_map = {a.abbr: a for a in abbrs}
    assert "n." in abbr_map and abbr_map["n."].mdf_marker == "ps"
    assert "v. tr." in abbr_map and abbr_map["v. tr."].mdf_marker == "ps"
    assert "cf." in abbr_map and abbr_map["cf."].mdf_marker == "cf"

    trans = (
        "<b>DÏM'-E</b> <i>v. tr.</i> To make sonorous, big.\n"
        "<i>Odïme uyu ke itöñ</i> He makes his voice big.\n"
        "<b>ABAK</b> <i>n.</i> 1. Dawn, early morning; 2. East.\n"
    )
    genome = induce_dictionary_genome("ibibio_sample", transcription_text=trans, intro_text=intro)
    rule_ids = {r.rule_id for r in genome.rules}
    assert "R_ENTRY_BOLD_HEADWORD" in rule_ids
    assert "R_POS_ITALIC_ABBR" in rule_ids
    assert "R_SENSE_NUMBERING" in rule_ids

    updated = update_rule_status(genome, "R_ENTRY_BOLD_HEADWORD", RuleStatus.CONFIRMED)
    assert updated.version == 2
    assert any(r.status == RuleStatus.CONFIRMED for r in updated.rules)


def test_lex_pipeline_produces_valid_mdf_and_exact_metrics() -> None:
    trans = (
        "<b>DÏM'-E</b> <i>v.</i> To make sonorous, big, as the voice.\n"
        "<i>Odïme uyu ke itöñ</i> He makes his voice big in his throat.\n"
        "<b>ABAK</b> <i>n.</i> 1. Dawn, early morning; 2. East.\n"
        "<b>KÁRA</b> <i>adj.</i> Dark, deep-colored; <i>cf.</i> KÁR-A.\n"
    )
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

    mdf_doc, genome, val, elapsed, peak_mb = run_lex_pipeline(trans, dictionary_id="test_dict")
    assert val.valid is True
    assert val.num_entries == 3

    metrics = evaluate_subtask2(gold_mdf, mdf_doc.raw_mdf)
    assert metrics.entry_f1 == 1.0
    assert metrics.mdf_fields_f1 == 1.0
    assert metrics.field_order_accuracy == 1.0
    assert metrics.read_order_error == 0.0


def test_mdf_validator_catches_malformed_entries() -> None:
    bad_mdf = "\\ps n.\n\\ge orphan before lx\n\n\\lx \n\\xe translation without xv\n"
    rep = validate_mdf(bad_mdf)
    assert rep.valid is False
    assert any(i.severity == "error" for i in rep.issues)
    assert any("without preceding '\\xv'" in i.message for i in rep.issues)
