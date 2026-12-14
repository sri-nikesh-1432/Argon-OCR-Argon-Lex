"""Pretrained Transformer Adapters for Argon-LEX (XLM-RoBERTa, mT5, ByT5) — CPU-compatible."""

from __future__ import annotations

from typing import Dict, List


SUPPORTED_LEX_MODELS: Dict[str, Dict[str, str]] = {
    "xlm-roberta-base": {
        "hf_id": "FacebookAI/xlm-roberta-base",
        "role": "token_classification",
        "license": "MIT",
    },
    "mt5-small": {
        "hf_id": "google/mt5-small",
        "role": "seq2seq_mdf_generation",
        "license": "Apache-2.0",
    },
    "byt5-small": {
        "hf_id": "google/byt5-small",
        "role": "byte_level_mdf_generation",
        "license": "Apache-2.0",
    },
}


def check_transformer_availability() -> Dict[str, bool]:
    try:
        import transformers  # noqa: F401
        import torch  # noqa: F401
        return {k: True for k in SUPPORTED_LEX_MODELS}
    except ImportError:
        return {k: False for k in SUPPORTED_LEX_MODELS}


def format_genome_conditioned_prompt(
    transcription_text: str,
    abbreviations: List[str],
    sense_style: str = "numeric_dot",
) -> str:
    """Format a structured prompt for mT5/ByT5/LLM seq2seq MDF generation conditioned on Dictionary Genome."""
    abbr_str = ", ".join(abbreviations) if abbreviations else "none"
    return (
        f"Parse dictionary transcription into SIL MDF (\\lx, \\ps, \\sn, \\ge, \\xv, \\xe, \\cf).\n"
        f"Genome Abbreviations: {abbr_str}\n"
        f"Sense Style: {sense_style}\n"
        f"Transcription:\n{transcription_text}"
    )
