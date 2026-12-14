# Proposed Contributions — ARGON (SIGTYP 2027)

> **Note:** These are **proposed** research contributions under investigation. No contribution is claimed as established until validated by the experiments in `research/EXPERIMENTAL_PROTOCOL.md`.

1. **Three-Stage Decoupled Architecture (`ARGON-OCR`, `ARGON-LEX`, `ARGON-COMBINED`)**
   - Independently executable, testable, and evaluable systems for Subtask 1 (Faithful Transcription), Subtask 2 (Lexicographic Parsing), and the Combined Task, enabling strict error-propagation isolation between OCR and parsing.

2. **Dictionary Genome (Executable, Evidence-Backed Convention Induction)**
   - A versioned, machine-readable JSON/YAML representation of a dictionary's lexical, structural, visual, and constraint conventions—distinguishing directly observed, automatically inferred, human-confirmed, uncertain, and conflicting rules with source-page provenance.

3. **Evidence-Constrained OCR–Parser Feedback**
   - A conservative disambiguation mechanism where lexicographic constraints can re-rank *visually plausible* OCR hypotheses without ever overriding visual evidence or normalizing vernacular orthography.

4. **Correction-Driven Grammar Refinement with Visual Provenance**
   - A human-in-the-loop workflow linking every MDF field back to its PDF bounding box, OCR candidates, and supporting Genome rules, and generalizing recurring linguist corrections into auditable rule proposals.
