"""Argon-Combined End-to-End Evaluator."""

from __future__ import annotations

from pydantic import BaseModel

from shared.schemas.genome_schema import Subtask2Metrics
from shared.schemas.transcription_schema import Subtask1Metrics
from src.adapters.lex_adapter import evaluate_lex
from src.adapters.ocr_adapter import evaluate_ocr


class CombinedMetrics(BaseModel):
    subtask1: Subtask1Metrics
    subtask2: Subtask2Metrics


def evaluate_combined(
    gold_transcription: str,
    pred_transcription: str,
    gold_mdf: str,
    pred_mdf: str,
) -> CombinedMetrics:
    s1 = evaluate_ocr(gold_transcription, pred_transcription)
    s2 = evaluate_lex(gold_mdf, pred_mdf)
    return CombinedMetrics(subtask1=s1, subtask2=s2)
