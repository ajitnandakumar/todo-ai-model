# EXP-001 — Delay drivers, delay model and deadline suggestions

- **Frozen.** Executed in the first session and written up after the fact (`EXP-001_SPEC.md`). Do not change its code, outputs or report. A new question is a new experiment.
- Only exception: path fixes needed by a repo restructure, named in a setup spec. They must leave every output unchanged.
- Scripts run from the repo root, in order: `python sandbox/EXP-001-spike-delay-final-deadline/analysis/01_data_audit.py` … `07_export_model_pack.py`. `06_score_task.py --verify` checks the scoring function against the saved results.
- Commands must work in PowerShell.
