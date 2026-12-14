# Ablation Study — ARGON (SIGTYP 2027)

## Observed Findings on Synthetic Fixtures
1. **Grammar-Aware Parsing vs. Sequence-Labeling Baseline (`E7` vs. `E4`):**
   - `E4_SeqLabel_Baseline` achieves `Entry F1 = 1.0000` on clean bold-headword lines, but `MDF Fields F1` drops to `0.2727–0.4000` because a line-level classifier does not segment inline `\ps`, `\sn`, `\ge`, and `\cf` fields.
   - `E7_Full_ARGON` achieves `MDF Fields F1 = 1.0000` across all three synthetic fixtures.
2. **Dictionary Genome vs. No-Genome Ablation (`E7` vs. `E8`):**
   - On `unseen_custom_abbr`, `E8` also reached `1.0000` because the custom abbreviations (`kb.`, `gl.`, `pr.`) were italicized (`<i>kb.</i>`), allowing the italic-POS heuristic to recover them without the introduction.
   - **Research Implication:** To genuinely falsify or validate Hypothesis H1 (`Dictionary Genome`), upcoming MUDIDI experiments must specifically evaluate dictionaries where POS/grammatical abbreviations are *not* uniquely italicized or where non-standard sense/gloss conventions appear.

## Pending Ablations (Requires MUDIDI & Scanned OCR Backends)
- `E1` (Tesseract), `E2` (PaddleOCR), `E3` (Open-weight OCR/VLM)
- `E9` (Without visual evidence / `<b>` & `<i>` tags stripped)
- `E10` (Without correction-driven refinement on multi-page dictionaries)
- `E11` (Without constrained feedback on noisy scanned OCR lattices)
