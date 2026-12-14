# Experimental Protocol — ARGON (SIGTYP 2027)

## 1. Data Split & Leakage Prevention
- **Zero Gold Leakage:** Official test gold annotations are never touched during development or training.
- **Dictionary-Level Holdouts:** When evaluating unseen-dictionary generalization, entire dictionaries are held out (never random page splits within the same dictionary).
- **Within-Dictionary Adaptation:** Measured separately by holding out later pages ($k+1 \dots N$) after observing/correcting pages $1 \dots k$.
- **Gated Data Handling:** `Davidsamuel101/MUDIDI` (CC BY-NC 4.0) is stored locally under `data/mudidi/` (gitignored) and never committed. All unit/integration tests run on synthetic multilingual fixtures in `tests/fixtures/` so the system is fully testable without gated data.

## 2. Three-View Evaluation
Every experiment is reported across three views:
1. **Subtask 1 (ARGON-OCR):** `GCER`, `WER`, `Markup F1`, `ReadOrderError`
2. **Subtask 2 (ARGON-LEX on Gold Transcriptions):** `Entry F1`, `MDF Fields F1`, `ReadOrderError`
3. **Combined Task (ARGON-COMBINED End-to-End):** `GCER`, `WER`, `Markup F1`, `Entry F1`, `MDF Fields F1`, `ReadOrderError`

## 3. Experimental Matrix (E1–E13)
| ID | Configuration | Purpose | Status |
|---|---|---|---|
| E1 | Tesseract + rule-based MDF parser | Classical baseline | Pending |
| E2 | PaddleOCR + rule-based MDF parser | OCR baseline | Pending |
| E3 | Open-weight OCR/VLM + parser | Modern OCR baseline | Pending |
| E4 | OCR + sequence-labeling parser | Parsing baseline | Pending |
| E5 | Dictionary Genome (introduction-only) | Value of intro extraction | Pending |
| E6 | Dictionary Genome (visual + structural) | Value of visual/page induction | Pending |
| E7 | Full ARGON (Genome + visual + feedback + refinement) | Integrated system | Pending |
| E8 | Full ARGON without Dictionary Genome | Genome ablation | Pending |
| E9 | Full ARGON without visual evidence | Visual reasoning ablation | Pending |
| E10 | Full ARGON without correction-driven refinement | Refinement ablation | Pending |
| E11 | Full ARGON without constrained feedback | Feedback ablation | Pending |
| E12 | ARGON-LEX on Gold Stage 1 transcriptions | Isolate parser accuracy | Pending |
| E13 | ARGON-LEX on Predicted ARGON-OCR transcriptions | Measure OCR→Parser propagation | Pending |

## 4. Efficiency & Resource Measurements
For every run, record: runtime per page (s), total runtime (s), peak RAM (MB), CPU/GPU utilization, API token/cost (if optional external adapter used; 0 for local), and human correction count/time.
