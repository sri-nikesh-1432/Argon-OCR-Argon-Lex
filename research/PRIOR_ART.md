# Prior Art Investigation — ARGON (SIGTYP 2027)

> **Epistemic Hygiene Notice:** Every entry below separates **Verified Published Findings** (directly observed from authoritative references or literature searches), **Our Interpretations**, **Unverified Hypotheses**, and **Remaining Research Opportunity**. No citations have been fabricated.

---

## 1. MUDIDI: A Two-Stage Framework for Multilingual Dictionary Digitization with Language Models
- **Authors:** David Samuel Setiawan, Temuulen Khishigsuren, Milind Agarwal, et al.
- **Year:** 2026 (EMNLP 2026 / arXiv preprint)
- **URL:** https://arxiv.org/pdf/2606.09435 | Dataset: https://huggingface.co/datasets/Davidsamuel101/MUDIDI
- **Research Problem:** Digitizing legacy, printed, public-domain multilingual dictionaries into structured machine-readable MDF records while isolating transcription errors from parsing errors.
- **Methodology:** Two-stage decomposition:
  - Stage 1: Page-level OCR and markup (`<b>`, `<i>`) preservation (`ocr_text`).
  - Stage 2: Entry segmentation and mapping to SIL Multi-Dictionary Formatter (`\lx`, `\ps`, `\ge`, `\sn`, `\xv`, `\xe`, etc.) (`mdf_text`), using dictionary introductory pages as contextual input.
- **Dataset:** 30 public-domain dictionaries (HathiTrust scans), 90 annotated transcription pages, 10 pages with Stage 2 MDF annotations, CC BY-NC 4.0 (gated).
- **Verified Published Findings:** Decoupling Stage 1 (faithful transcription) from Stage 2 (lexicographic parsing) enables fine-grained diagnosis of OCR vs. parsing failures across diverse writing systems and lexicographic traditions. Introductory pages provide useful contextual information for Stage 2.
- **Limitations:**
  - Sequential two-stage information flow: Stage 1 does not receive structural/lexicographic feedback from Stage 2, and Stage 2 relies on raw prompt conditioning rather than an explicit, testable, versioned grammar.
  - No explicit source-to-output region provenance or human correction-to-rule refinement loop.
- **Relationship to ARGON & Potential Overlap:** MUDIDI is the foundational prior-work baseline for SIGTYP 2027. Passing introductory text in a prompt is already established by MUDIDI and **cannot** be claimed as novel by ARGON.
- **Remaining Research Opportunity:** Explicit, evidence-backed, executable convention induction (**Dictionary Genome**), constrained bidirectional feedback between OCR candidates and lexicographic constraints without silent hallucination, and correction-driven grammar refinement.

---

## 2. SIGTYP 2027 Shared Task on Collaborative Dictionary Digitization
- **Organizers:** SIGTYP (ACL Special Interest Group on Linguistic Typology), COLING 2027 Workshop
- **Year:** 2026–2027
- **URL:** https://sigtyp.github.io/st2027-dicts.html | Repo: https://github.com/sigtyp/ST2027/
- **Research Problem:** Benchmarking faithful transcription (Subtask 1), dictionary parsing into MDF (Subtask 2), and end-to-end combined digitization (Combined Task) on unseen dictionaries.
- **Verified Specifications:**
  - Subtask 1 Metrics: `GCER` (Grapheme Character Error Rate), `WER` (Word Error Rate), `Markup F1` (`<b>`, `<i>`), `ReadOrderError` (line successor order).
  - Subtask 2 Metrics: `Entry F1`, `MDF Fields F1` (with relaxed capitalization/punctuation matching + field order), `ReadOrderError`.
  - Official Tools: `st2027-check-mdf` and `st2027-eval`.
  - Note: Test dictionaries are **unseen** dictionaries, requiring cross-dictionary generalization rather than memorization of training dictionaries.

---

## 3. GROBID-Dictionaries
- **Authors:** Mohamed Khemakhem, Laurent Romary, et al. (Inria / ALMAnaCH)
- **Year:** 2017–2020
- **URL:** https://hal.science/ (via ELEXIS / Inria)
- **Research Problem:** Automated structuring of retro-digitized legacy dictionaries into TEI-XML (`TEI Lex-0`).
- **Methodology:** Cascading Conditional Random Fields (CRFs) operating at multiple granularities: dictionary segmentation, body segmentation, lexical entry level, and form/sense level.
- **Verified Published Findings:** Cascading sequence labeling over layout/typography features outperforms brittle hand-crafted regex grammars on historical dictionaries with OCR noise.
- **Limitations:** Requires annotated training data per dictionary style or domain; outputs TEI-XML rather than MDF; does not induce an explicit, human-inspectable, versioned grammar from dictionary introductions + unlabeled pages; does not feed structural constraints back to OCR candidate selection.
- **Relationship to ARGON:** Demonstrates the value of typographic/visual features (`<b>`, `<i>`, indentation) and hierarchical segmentation. ARGON's Dictionary Genome aims to make structural rules explicit, inspectable, and adaptable across unseen dictionaries without per-dictionary CRF retraining.

---

## 4. TEI Lex-0 & ELEXIS Retro-Digitization Ecosystem
- **Organization:** ELEXIS (European Lexicographic Infrastructure) / DARIAH
- **URL:** https://lex-0.org/
- **Research Problem:** Standardizing heterogeneous digitized dictionaries into interoperable schemas (`TEI Lex-0`, `OntoLex-Lemon`).
- **Relevant Contribution:** Establishes strict structural schemas for `<entry>`, `<form>`, `<gramGrp>`, `<sense>`, `<etym>` to enable cross-dictionary tooling.
- **Limitations:** Focuses on post-OCR schema standardization rather than end-to-end OCR-to-MDF digitization or low-resource/endangered language community workflows.

---

## 5. SIL Multi-Dictionary Formatter (MDF) & Shoebox/Toolbox
- **Organization:** SIL International
- **URL:** https://software.sil.org/
- **Research Problem:** Standard backslash-marker format (`\lx`, `\ps`, `\ge`, `\gn`, `\de`, `\sn`, `\hm`, `\va`, `\xv`, `\xe`, `\cf`, `\se`, etc.) for field linguists and endangered-language communities.
- **Relationship to ARGON:** Official target representation for SIGTYP 2027 Subtask 2 and Combined Task.

---

## 6. Constrained Decoding & WFSTs for Post-OCR Correction
- **Methodology:** Weighted Finite-State Transducers (WFSTs, e.g., OpenFST: `OCR ∘ T ∘ L`) and Grammar-Constrained Decoding (GCD) for LLMs (masking invalid tokens against CFGs/FSMs).
- **Verified Findings:** Constraining decoding with lexical/structural grammars reduces structural and non-word OCR errors.
- **Critical Risk for Dictionary Digitization:** Hard lexical constraints (forcing unfamiliar vernacular words into a known wordlist) **must not** be applied to dictionary headwords or vernacular examples, because dictionaries document *new or low-resource* words! Doing so causes silent hallucination and destroys original orthography.
- **Remaining Research Opportunity:** **Evidence-constrained** (not lexicon-forcing) feedback: using structural/abbreviation grammar and visual typography to rank *existing* OCR visual hypotheses only when visual evidence is genuinely ambiguous, while preserving irreducible uncertainty.

---

## 7. Summary of What Existing Systems Cannot Do
1. **Unseen-Dictionary Convention Discovery:** Automatically induce a machine-readable, evidence-backed, versioned specification of how an unfamiliar dictionary works (its *Dictionary Genome*) from introductions + visual layout + unlabeled pages.
2. **Hallucination-Free OCR–Parser Feedback:** Allow lexicographic structure to disambiguate OCR candidate hypotheses *only* within visual evidence bounds, never inventing characters or normalizing vernacular spelling.
3. **Correction-Driven Rule Refinement:** Turn a linguist's localized entry/field correction into a testable, auditable structural rule proposal across the rest of the dictionary.
4. **End-to-End Provenance:** Link every MDF field back to its exact transcription line, candidate alternatives, grammar rule ID, and PDF bounding box.
