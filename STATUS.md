# ARGON Implementation Status

Last Updated: 2026-12-14

## Completed Components
- [x] **Repository Structure:** `Argon-OCR/`, `Argon-LEX/`, `Argon-Combined/`, `shared/`, `interface/`, `research/`, `scripts/`, `tests/`, `configs/`.
- [x] **MUDIDI Dataset Integration:** Downloaded all 361 text/MDF/JSON/YAML annotations across 30 dictionaries + 5 sample dictionary page PDFs to gitignored `data/mudidi/`.
- [x] **System 1 — `Argon-OCR` (Subtask 1):** NativePDF, RapidOCR (PP-OCR ONNX), PaddleOCR, Kraken, Surya, docTR, Tesseract, OpenCV fallback adapters; hybrid PDF visual-OCR routing; column & reading-order detection; `<b>`/`<i>` markup reconstruction; Subtask 1 evaluator; 6/6 tests passing; benchmarked on 5 real MUDIDI PDF pages.
- [x] **System 2 — `Argon-LEX` (Subtask 2):** Dictionary Genome induction, grammar-aware parser (including `/ph` phonological extraction), TF-IDF+LogReg `E4` baseline, transformer adapters (`xlm-roberta-base`, `mt5-small`, `byt5-small`), MDF serializer & validator, trained & evaluated on 10 real MUDIDI Stage 2 dictionaries (7 train / 3 unseen test), 3/3 tests passing.
- [x] **System 3 — `Argon-Combined`:** Isolated adapters calling `Argon-OCR` and `Argon-LEX`, constrained feedback, provenance linker, correction-driven refinement, 2/2 tests passing.
- [x] **Web Application:** FastAPI backend (2/2 API tests passing) + React/TypeScript/Vite/Tailwind frontend (`tsc -b && vite build` passing).

## Verified Test Results
- `Argon-OCR/tests/test_argon_ocr.py`: **6 passed**
- `Argon-LEX/tests/test_argon_lex.py`: **3 passed**
- `Argon-Combined/tests/test_argon_combined.py`: **2 passed**
- `tests/integration/test_api.py`: **2 passed**
- `interface/frontend`: `tsc -b && vite build` **passed**

## Next Engineering Priorities
1. Add visual bold/italic typography classifier on cropped word/line regions for `RapidOCR` / `PaddleOCR` to lift `Markup F1` on scanned MUDIDI pages.
2. Expand `Argon-LEX` Dictionary Genome to induce multilingual gloss markers (`\gn`, `\gr`, `\dn`) and subentry/classifier tags (`\np`, `\nt`, `\mr`) from `mdf_parsing_guide.json` / `Intro.pdf`.
3. Fine-tune `xlm-roberta-base` and `byt5-small` on GPU using the 7-dictionary MUDIDI Stage 2 train split.
