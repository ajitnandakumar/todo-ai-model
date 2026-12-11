# Experiment report template

| Field | Value |
|---|---|
| Version | v0.1 |
| Date | 2026-12-11 |
| Use | The docs session copies everything below the line **Copy from here** into `sandbox/EXP-nnn-…/EXP-nnn_REPORT.md` when the spec is written, and pre-fills one Summary row per hypothesis (`not run`). The coding agent fills in the rest. Placeholders are in `{…}`. Adapted from the Human's Trio project template v0.2, with one result per hypothesis and a Key numbers section. |

## Change history

| Version | Date | Change |
|---|---|---|
| v0.1 | 2026-12-11 | First version |

---

**Copy from here**

---

# EXP-nnn_REPORT — {title from spec}

| Field | Value |
|---|---|
| Template | v{x.y} |
| Type | spike |
| Spec | `EXP-nnn_SPEC.md` v{x.y} |
| Iterations | {n} ({iteration executed}) |
| Branch | `{branch}` |
| Dates | {start} – {end} |
| Status | {in progress: steps done / complete} |
| Commits | step {n}: `{hash}` · step {n}: this commit |

_(The coding agent writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it against the outputs before each commit.)_

---

## Summary

_(List every hypothesis from the start; mark one not yet run as "not run", with "—" for Deviation.)_

| ID | Hypothesis | Deviation | Result |
|---|---|---|---|
| H-nn | {exact copy from spec} | None / Yes (see H-nn) | {PASS / FAIL / INCONCLUSIVE / not run} |

## Key numbers

_(The few numbers a reader needs, each with the output file it comes from.)_

| Measure | Value | Source |
|---|---|---|
| {e.g. test AUC} | {value} | `outputs/{file}` |

---

## Experiment details

_(Add a hypothesis's section when it is run, in ID order. If run more than once, label each run in Observation (Run 1, Run 2, …); the Result names the run that counts and why.)_

### H-nn — {hypothesis, exact copy from spec}

**Deviation:** None. / Location: {spec section, item ID}. Old: {original}. New: {used instead}. Reason: {why}.

**Observation:**
- {fact} — `outputs/{file}` or script output

**Inference:**
- {reasoning from the observation}
- Unconfirmed: {inference the observation does not settle}

**Result:** {PASS / FAIL / INCONCLUSIVE} — {one line why, against the pass rule}

---

## Observations beyond the hypotheses

_(Anything found that is not part of a hypothesis. State its inference and what it means for the model or the viewer. Write "None." if there are none.)_

1. **{Short title}**
   - Observation: {fact} — {source}
   - Inference: {reasoning}
   - Implication: {for the model or viewer}
   - Found during: {action or H-ID}

---

## Deviations beyond the hypotheses

_(Deviations from the spec outside its hypotheses. Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| 1 | {spec section / item ID} | {original} | {used instead} | {why} |

---

## Verdict

_(Written at the end. The coding agent drafts it; the Human and the docs session review it.)_

{Answer to the spec's objective, with the hypotheses that decide it.}
