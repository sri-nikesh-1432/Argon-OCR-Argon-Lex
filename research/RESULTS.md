# Experimental Results — ARGON (SIGTYP 2027)

All results below are **actual measured outputs** from executable scripts in this repository.

## 1. Real MUDIDI Dataset (`Davidsamuel101/MUDIDI`) — Subtask 1 (`Argon-OCR`)
Measured via `python Argon-OCR/scripts/benchmark_mudidi_ocr.py` (`Argon-OCR/experiments/results/mudidi_subtask1_results.json`):

| Dictionary | Page | Backend | GCER | WER | Markup F1 |
|---|---|---|---|---|---|
| `Assyrian-English` | `page_352` | `rapidocr_ppocr` | 0.3566 | 0.4839 | 0.0000 |
| `Assyrian-English` | `page_39` | `rapidocr_ppocr` | 1.0606 | 1.1638 | 0.0000 |
| `Bengalese-English` | `page_105` | `rapidocr_ppocr` | 0.7953 | 0.8943 | 0.0000 |
| `Bengalese-English` | `page_54` | `rapidocr_ppocr` | 0.8170 | 0.9568 | 0.0000 |
| `Efik-English` | `page_13` | `rapidocr_ppocr` | 0.7662 | 0.9325 | 0.0000 |

**Key Diagnostic Finding:** HathiTrust MUDIDI PDFs are `HYBRID` (scanned page images with noisy embedded OCR). Switching `HYBRID` pages to visual `RapidOCR` improved `Assyrian-English page_352` WER from `0.8211` → `0.4839` and `Bengalese-English page_105` WER from `1.0878` → `0.8943`. `Markup F1 = 0.0000` because `RapidOCR` does not emit `<b>`/`<i>` tags (identifying visual typography classification as a priority).

## 2. Real MUDIDI Dataset (`Davidsamuel101/MUDIDI`) — Subtask 2 (`Argon-LEX`)
Trained on 7 MUDIDI Stage 2 dictionaries (`Chukchi-Russian`, `Circassian-English-Turkish`, `Efik-English`, `Evenki-Russian`, `Greek-English`, `Iñupiatun Eskimo-English`, `Kashmiri-English`) and evaluated on **3 held-out unseen dictionaries** via `python Argon-LEX/scripts/train_on_mudidi.py`:

| Unseen Test Dictionary | Page | E4 Entry F1 | Argon-LEX Entry F1 | E4 MDF Fields F1 | Argon-LEX MDF Fields F1 | Valid MDF |
|---|---|---|---|---|---|---|
| `Na-English-Chinese-French` | `page_19` | 0.5600 | **0.8750** | 0.0633 | **0.2000** | True |
| `Nahuatl-French` | `page_74` | 0.9062 | **0.9677** | 0.1865 | **0.2143** | True |
| `Tiri-English` | `page_15` | 0.7229 | **0.7317** | 0.4425 | **0.5354** | True |

## 3. Synthetic Multilingual Held-Out Fixtures (`scripts/reproduce_experiments.py`)
- `E12_LEX_Gold_Trans` & `E7_Full_ARGON`: `GCER = 0.0000`, `Markup F1 = 1.0000`, `Entry F1 = 1.0000`, `MDF Fields F1 = 1.0000` across `ibibio_1col`, `bambara_2col`, and `unseen_custom_abbr`.
- `E4_SeqLabel_Baseline`: `Entry F1 = 1.0000`, `MDF Fields F1 = 0.2727–0.4000`.
