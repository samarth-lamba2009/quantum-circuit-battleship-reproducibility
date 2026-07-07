# Reproducibility package for “Empirical Evaluation of Stochastic Rule Layers in a Partially Observable Battleship Game”

This repository contains code, final trace-run outputs, raw trial logs, summary files, manuscript table exports, paired layout banks, validation outputs, and representative layout visualizations for the manuscript.

## Final Trace-Run Summary

- 160 configurations
- 6,400 completed two-player games
- 40 runs per configuration
- 0 failed games
- all trials two-player
- paired layout packets reused across rule levels
- Qiskit statevector executor
- board sizes: 5x5 and 10x10
- policies: random, checkerboard, belief-state, greedy
- rule levels: L0, L1, L2, L3
- main measurement probability: p = 0.50
- sensitivity probabilities: p = 0.25 and p = 0.75

Main run command:

```bash
PYTHONPATH=backend python -m app.experiments.runner --trials 40 --seed 42 --output-dir backend/experiment_outputs/final_traceable_manuscript_run_20260703_191713
```

## Folder Contents

- `backend/app/experiments/` contains experiment-generation and visualization code used to produce and inspect the trace outputs.
- `backend/tests/` contains the experiment support tests used during verification.
- `data/final_traceable_manuscript_run_20260703_191713/` contains the final trace-run outputs used for the manuscript.
- `data/final_traceable_manuscript_run_20260703_191713/layout_visuals/` contains the 8 representative visualization files listed in the manifest.
- `data/final_traceable_manuscript_run_20260703_191713/audit/` contains the Table 4 difference report used to confirm the final trace values.

## How To Verify Manuscript Values

The manuscript table values are available in:

- `data/final_traceable_manuscript_run_20260703_191713/manuscript_table_values_from_trace_run.csv`
- `data/final_traceable_manuscript_run_20260703_191713/manuscript_table_values_from_trace_run.md`
- `data/final_traceable_manuscript_run_20260703_191713/table1_trace_values.csv`
- `data/final_traceable_manuscript_run_20260703_191713/table2_trace_values.csv`
- `data/final_traceable_manuscript_run_20260703_191713/table3_trace_values.csv`
- `data/final_traceable_manuscript_run_20260703_191713/table4_l3_trace_values.csv`

The raw logs used to compute these values are:

- `data/final_traceable_manuscript_run_20260703_191713/trial_logs_main_p050.csv`
- `data/final_traceable_manuscript_run_20260703_191713/trial_logs_sensitivity_p025_p075.csv`

## Belief-Policy Validation

`data/final_traceable_manuscript_run_20260703_191713/belief_policy_validation.json` confirms that:

- the initial belief distribution normalizes to 1;
- misses remove impossible states;
- branch-resolution updates match the selected branch;
- the belief policy selects the highest-scoring legal coordinate, with lexicographic tie handling in the tied case.

## Layout Pairing

`data/final_traceable_manuscript_run_20260703_191713/layout_bank_5x5.json` and `data/final_traceable_manuscript_run_20260703_191713/layout_bank_10x10.json` store paired layout packets, branch candidates, and linked-coordinate candidates used across levels. These files support paired comparisons across L0-L3 and representative visualization of branch and linked-damage structure.

## Traceability

`MANUSCRIPT_TRACEFILE.md` records the cleaned trace metadata, package CSV hashes, generator code paths, and validation confirmations. The public tracefile intentionally uses repository-relative paths rather than local absolute machine paths.
