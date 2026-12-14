# ARGON — Adaptive, Evidence-Grounded Collaborative Dictionary Digitization (SIGTYP 2027)

ARGON is a reproducible, three-stage multilingual dictionary digitization research system targeting the **SIGTYP 2027 Shared Task on Collaborative Dictionary Digitization (Combined Task)**.

## Three Independent Systems
1. **`Argon-OCR/` (Subtask 1 — Faithful Transcription):** PDF classification, selective rendering, multi-column & reading-order resolution, `<b>`/`<i>` markup reconstruction, Unicode script detection, and Subtask 1 evaluation (`GCER`, `WER`, `Markup F1`, `ReadOrderError`).
2. **`Argon-LEX/` (Subtask 2 — Lexicographic Parsing & Dictionary Genome):** Induces a versioned, evidence-backed **Dictionary Genome** from introductory pages and transcription structure, parses transcriptions into validated SIL MDF (`\lx`, `\ps`, `\sn`, `\ge`, `\xv`, `\xe`, `\cf`), and evaluates `Entry F1`, `MDF Fields F1`, and `ReadOrderError`.
3. **`Argon-Combined/` (Combined Task):** Connects `Argon-OCR` and `Argon-LEX` via stable adapters with **Evidence-Constrained OCR–Parser Feedback**, **Correction-Driven Grammar Refinement**, and end-to-end PDF-to-MDF provenance.

## Quickstart

### Run Independent Tests
```bash
pytest Argon-OCR/tests/test_argon_ocr.py -v
pytest Argon-LEX/tests/test_argon_lex.py -v
pytest Argon-Combined/tests/test_argon_combined.py -v
pytest tests/integration/test_api.py -v
```

### Run CLI Pipelines
```bash
python Argon-OCR/src/cli.py transcribe path/to/dict.pdf -o outputs/ocr
python Argon-LEX/src/cli.py parse outputs/ocr/dict.txt --dictionary my_dict -o outputs/lex
python Argon-Combined/src/cli.py run --input path/to/dict.pdf -o outputs/combined
```

### Run Reproducible Benchmarks
```bash
python scripts/reproduce_experiments.py
```

### Launch Full-Stack Research Instrument
```bash
uvicorn interface.backend.main:app --reload --port 8000
cd interface/frontend && npm run dev
```
