# Experimental Results — ARGON (SIGTYP 2027)

All results below were measured by running `python scripts/reproduce_experiments.py` (`experiments/results/benchmark_results.json` and `experiments/results/benchmark_results.csv`).

## 1. Synthetic Multilingual Held-Out Dictionary Fixtures (Measured)

| Experiment | Dictionary | GCER | WER | Markup F1 | Entry F1 | MDF Fields F1 | ReadOrderError | Runtime (s) |
|---|---|---|---|---|---|---|---|---|
| `E12_LEX_Gold_Trans` | `ibibio_1col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0164 |
| `E4_SeqLabel_Baseline` | `ibibio_1col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.2727 | 0.0000 | 0.2121 |
| `E8_No_Genome_Ablation` | `ibibio_1col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.4732 |
| `E7_Full_ARGON` | `ibibio_1col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.2428 |
| `E12_LEX_Gold_Trans` | `bambara_2col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0048 |
| `E4_SeqLabel_Baseline` | `bambara_2col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.4000 | 0.0000 | 0.2587 |
| `E8_No_Genome_Ablation` | `bambara_2col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.9048 |
| `E7_Full_ARGON` | `bambara_2col` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.4398 |
| `E12_LEX_Gold_Trans` | `unseen_custom_abbr` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0037 |
| `E4_SeqLabel_Baseline` | `unseen_custom_abbr` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 0.3158 | 0.0000 | 0.3293 |
| `E8_No_Genome_Ablation` | `unseen_custom_abbr` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.2438 |
| `E7_Full_ARGON` | `unseen_custom_abbr` | 0.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.4431 |

## 2. Gated MUDIDI Dataset (`Davidsamuel101/MUDIDI`) & External OCR Backends
- **Status:** **Pending** (requires Hugging Face authentication for gated `Davidsamuel101/MUDIDI` access and external Tesseract/PaddleOCR/Kraken/GPU environment).
- **Important Note:** Official `st2027-eval` and `st2027-check-mdf` commands could not be cloned in this environment due to `SEC_E_UNTRUSTED_ROOT`; local ST2027-compatible evaluators were used for the synthetic benchmarks above.
