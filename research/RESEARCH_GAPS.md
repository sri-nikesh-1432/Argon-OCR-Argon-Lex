# Research Gaps — ARGON (SIGTYP 2027)

Based on the verified prior art in `research/PRIOR_ART.md`, we identify five concrete technical and scientific gaps:

1. **Implicit vs. Explicit Convention Representation (Beyond Prompt Stuffing)**
   - *Prior Art:* MUDIDI passes introductory pages as unstructured prompt context to language models.
   - *Gap:* Unstructured prompt context is opaque, unversioned, untestable across pages, and cannot be inspected, approved, or corrected by linguists. There is no machine-readable, evidence-backed representation of a dictionary's lexical, structural, and visual conventions.

2. **One-Way Error Propagation (OCR → Parser)**
   - *Prior Art:* Sequential pipelines (MUDIDI, GROBID-Dictionaries) treat OCR and parsing as strictly unidirectional.
   - *Gap:* Ambiguous OCR characters (e.g., `l` vs `I`, `rn` vs `m`, missing diacritics, `<b>` vs `<i>` boundary shifts) propagate silently into MDF errors, while unconstrained LLM post-correction risks hallucinating or normalizing endangered-language orthography.

3. **Lack of Cross-Dictionary Zero/Few-Shot Generalization Diagnostics**
   - *Prior Art:* Many parsing benchmarks split pages randomly or evaluate on known dictionary styles.
   - *Gap:* SIGTYP 2027 tests on **unseen dictionaries** with different languages, scripts, column layouts, and abbreviation conventions. Systems must be evaluated under strict **dictionary-level holdouts** to separate memorization from convention induction.

4. **Static Post-Editing Without Rule Learning**
   - *Prior Art:* Existing digitization tools treat human corrections as isolated string edits.
   - *Gap:* When a linguist fixes a recurring structural mistake (e.g., indented subentries or italicized grammatical labels), the system does not induce a reusable rule or surface other affected entries for review.

5. **Missing End-to-End Visual Provenance in MDF Workflows**
   - *Prior Art:* Standard MDF exports are flat backslash text files disconnected from source PDF coordinates.
   - *Gap:* Linguists and evaluators cannot click an MDF field (`\ps`, `\ge`, `\xv`) to inspect the exact PDF region, OCR candidates, and structural rule that produced it.
