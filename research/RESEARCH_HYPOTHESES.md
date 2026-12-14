# Research Hypotheses — ARGON (SIGTYP 2027)

All hypotheses below are formulated to be **empirically testable and falsifiable** under dictionary-level holdouts using the official ST2027 metrics (`GCER`, `WER`, `Markup F1`, `ReadOrderError`, `Entry F1`, `MDF Fields F1`).

---

## Hypothesis 1 (Primary): Executable Dictionary Genome Induction
- **Research Question:** Does inducing an explicit, evidence-backed, executable **Dictionary Genome** (lexical, structural, visual, and constraint rules) from introductory pages and unlabeled dictionary pages improve MDF parsing (`Entry F1`, `MDF Fields F1`) on **unseen dictionaries** compared to (a) rule-based baselines without genome induction and (b) unstructured introduction-prompt conditioning?
- **Motivation:** Dictionaries vary widely in typography, abbreviation sets, sense numbering, and entry boundaries, yet each dictionary is internally consistent.
- **Independent Variables:**
  - `IV1`: Parsing architecture (rule-based baseline vs. sequence-labeling baseline vs. Dictionary Genome-guided parser).
  - `IV2`: Genome induction source (none vs. introduction-only vs. visual+structural page patterns vs. full Genome).
- **Dependent Variables:** `Entry F1`, `MDF Fields F1`, `ReadOrderError` (Subtask 2 & Combined).
- **Baselines:** E1/E2 (rule-based MDF parser), E4 (sequence-labeling parser), E8 (full system without Dictionary Genome).
- **Experimental Controls:** Identical input transcriptions (both gold Stage 1 transcriptions and predicted ARGON-OCR transcriptions), fixed random seeds, strict dictionary-level holdout splits.
- **Expected Outcome:** Genome-guided parsing achieves higher `Entry F1` and `MDF Fields F1` on unseen dictionaries than baselines without Genome (E8), especially on dictionaries with non-standard abbreviation or sense conventions.
- **Falsification Conditions:** Hypothesis H1 is falsified if E7 (Full Genome) fails to outperform E8 (No Genome) or E4 (sequence-labeling baseline) on held-out unseen dictionaries, or if induced rules degrade `MDF Fields F1` due to over-constraining rare entry structures.

---

## Hypothesis 2 (Competing / Complementary): Evidence-Constrained OCR–Parser Feedback
- **Research Question:** Can bidirectional, evidence-constrained feedback between OCR candidate lattices and Dictionary Genome structural constraints reduce end-to-end `GCER`/`WER` and `MDF Fields F1` errors **without** increasing hallucinated or normalized vernacular headwords?
- **Motivation:** Dictionary OCR often produces ambiguous character/markup hypotheses (`l`/`I`, `<b>`/`<i>`, punctuation) that structural context can disambiguate—provided visual evidence remains binding.
- **Independent Variables:** Feedback mode (unidirectional OCR→Parser vs. evidence-constrained bidirectional feedback vs. unconstrained LLM post-correction).
- **Dependent Variables:** `GCER`, `WER`, `Markup F1`, `MDF Fields F1`, plus **Vernacular Preservation Rate** (absence of unauthorized spelling normalization).
- **Baselines:** E11 (Full system without constrained feedback), plus an unconstrained normalization baseline.
- **Experimental Controls:** Same OCR engine and same Dictionary Genome; only the candidate re-ranking / feedback module is toggled.
- **Expected Outcome:** Evidence-constrained feedback improves `Markup F1` and `MDF Fields F1` over E11 while maintaining 0% unauthorized headword fabrication on ambiguous cases.
- **Falsification Conditions:** Hypothesis H2 is falsified if feedback does not improve `MDF Fields F1` / `Markup F1` over E11, or if it introduces more transcription errors (higher `GCER`) than it resolves.

---

## Hypothesis 3 (Human-in-the-Loop): Correction-Driven Grammar Refinement
- **Research Question:** Does generalizing localized human corrections into testable Dictionary Genome rule updates reduce cumulative human post-editing effort (corrections per page / time per entry) across subsequent pages of an unfamiliar dictionary?
- **Motivation:** Community linguists digitizing a 500-page dictionary cannot manually fix the same structural convention 500 times.
- **Independent Variables:** Refinement mode (static isolated corrections vs. correction-driven Genome rule proposal & approval).
- **Dependent Variables:** Downstream `Entry F1` and `MDF Fields F1` on remaining pages of the same dictionary; simulated/measured correction count per 100 entries.
- **Baselines:** E10 (Full system without correction-driven refinement).
- **Experimental Controls:** Identical initial model, identical first-$k$ corrected pages ($k \in \{1, 2, 5\}$), evaluated on pages $k+1 \dots N$ of the same dictionary.
- **Expected Outcome:** Approving rules induced from the first $k$ corrected pages reduces required corrections on pages $k+1 \dots N$ compared to E10.
- **Falsification Conditions:** Hypothesis H3 is falsified if correction-induced rules fail to generalize to later pages of the same dictionary or cause false-positive regressions on held-out entries.
