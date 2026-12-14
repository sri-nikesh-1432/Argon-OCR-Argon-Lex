# Limitations — ARGON (SIGTYP 2027)

1. **Scanned OCR Binary Availability:** In the current Windows CPU-only environment, `tesseract`, `paddleocr`, and `pdftoppm` are not installed. Scanned PDFs are handled safely via `OpenCVLayoutFallbackBackend` (which detects text-line bounding boxes and marks them `uncertain=True` without fabricating text), while native/digital PDFs are extracted at full Unicode fidelity via PyMuPDF.
2. **Gated Dataset Access:** `Davidsamuel101/MUDIDI` (CC BY-NC 4.0) is gated on Hugging Face and has not yet been downloaded in this offline/SSL-restricted environment; current benchmark numbers are measured on synthetic multilingual dictionary fixtures.
3. **Official Evaluator Repository:** `git clone https://github.com/sigtyp/ST2027` failed with `schannel: SEC_E_UNTRUSTED_ROOT`. Local ST2027-compatible evaluators and validators are used, with subprocess hooks ready for `st2027-eval` and `st2027-check-mdf`.
4. **CPU-Only Compute:** `torch 2.12.0+cpu` (`cuda: False`) limits large VLM/transformer fine-tuning locally; transformer adapters (`XLM-RoBERTa`, `mT5`, `ByT5`) are implemented as modular adapters for GPU/cloud runs.
