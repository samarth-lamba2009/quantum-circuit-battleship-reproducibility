# Manuscript Tracefile

- Git commit hash: `58491fe7046b647304cdffbeff29713778a66bb9`
- Branch: `main`
- Run command: `PYTHONPATH=backend python -m app.experiments.runner --trials 40 --seed 42 --output-dir backend/experiment_outputs/final_traceable_manuscript_run_20260703_191713`
- Run timestamp: `2026-07-03T19:17:13+05:30`
- Output directory: `backend/experiment_outputs/final_traceable_manuscript_run_20260703_191713`
- Seed: `42`
- Trials per configuration: `40`
- Total completed games: `6400`
- Failed games count: `0`
- All trials two-player: `True`
- Completed configurations: `160`
- Python version: `Python 3.13.5`
- Package versions captured: `scipy==1.16.3`, `qiskit==2.3.0`, `numpy==2.3.5`, `matplotlib==3.10.8`

## Generated CSV Files And SHA256
- `data/final_traceable_manuscript_run_20260703_191713/fairness_summary.csv`: `93e6823b5ac4e6b8cb90ce7f22c187635158696cde020a07a13acab037c6c498`
- `data/final_traceable_manuscript_run_20260703_191713/l3_decomposition_summary.csv`: `754382d06ce9c3884e0004e44f25405f099450de68252568487df454d901c82c`
- `data/final_traceable_manuscript_run_20260703_191713/manuscript_table_values_from_trace_run.csv`: `4506b04266680cdec5d7b89f8a9f9f0e0bc3cdf40da58715528671940deae015`
- `data/final_traceable_manuscript_run_20260703_191713/summary_main_p050.csv`: `74679f9dd63b6c4cf9c0977ccfc76c2daf79608d7b46c25d4c4a704ed9bb58bf`
- `data/final_traceable_manuscript_run_20260703_191713/summary_sensitivity.csv`: `799288a2a65b48c5bcf1cc44c8602b86f24e34245dc591f15ff436ccd929fbb2`
- `data/final_traceable_manuscript_run_20260703_191713/table1_trace_values.csv`: `07bf27d0c5fabe0caddf33d4a06b7ff92bd336fe0dfa1083f039a0c34c276e4b`
- `data/final_traceable_manuscript_run_20260703_191713/table2_trace_values.csv`: `d4f018800bc6224dd10742353dfc66a9e57321d05740a87f4643c4030afdbdf1`
- `data/final_traceable_manuscript_run_20260703_191713/table3_trace_values.csv`: `db986a546b8f505fcb24c5d09000016c1521c8c7d0f5f8067015f1f72694440d`
- `data/final_traceable_manuscript_run_20260703_191713/table4_l3_trace_values.csv`: `d1c414726a2377ec5b6fcabed6757878900956784045d7c4cc062e7ea2e94a74`
- `data/final_traceable_manuscript_run_20260703_191713/trial_logs_main_p050.csv`: `688953a922a310d9015b26fb81a75e60ed4cd80a39d2cacdd6d169235fd4e36e`
- `data/final_traceable_manuscript_run_20260703_191713/trial_logs_sensitivity_p025_p075.csv`: `f2c5ba330d11bcc78dc7ebed3372fa2c2c231ee9946a42097ad0f1c0d2fdf5e4`
- `data/final_traceable_manuscript_run_20260703_191713/audit/table4_difference_report.csv`: `029b8e5c0dd222dbb07cb579c3526cc06019341936f934467bf1e6c15d07bfa5`

## Core Verification Files And SHA256
- `data/final_traceable_manuscript_run_20260703_191713/experiment_run_manifest.json`: `e91ad34c23715d6eaac20fb339701970b68d43cabeb89af344a77c1b15165dcb`
- `data/final_traceable_manuscript_run_20260703_191713/belief_policy_validation.json`: `a733ef664816dc7cb92f1ceffc5877204d4c41e7e8bcf6419f9e06cbd05a087c`
- `data/final_traceable_manuscript_run_20260703_191713/layout_bank_5x5.json`: `dd923180cee199b1e4eb325f76bcba3aa431412c9174f095ed4c742892e70c6d`
- `data/final_traceable_manuscript_run_20260703_191713/layout_bank_10x10.json`: `2019a01d3c022f9ea966bce8e1d850ff65218b3b154d8774b783e16f0dae3003`

## Generator Code Paths
- `backend/app/experiments/runner.py::run_requested_experiment` writes the final output set.
- `backend/app/experiments/runner.py::summarize` writes summary values for Tables 1 and 3.
- `backend/app/experiments/runner.py::fairness_summary` writes Table 2 values.
- `backend/app/experiments/runner.py::l3_decomposition_summary` writes L3 decomposition values for Table 4.
- `backend/app/experiments/layout_bank.py` defines paired layout, branch-candidate, and linked-coordinate generation.
- `backend/app/experiments/visualize_layouts.py` generates representative paired-layout visualizations.

## Traceability Confirmation
- `l3_decomposition_summary.csv` contains `sunk_ship_events`: `True`
- Manifest reports 160 configurations: `True`
- Manifest reports 6,400 completed games: `True`
- Manifest reports zero failed games: `True`
- Manifest reports all two-player trials: `True`
- Manifest reports 40 runs per configuration: `True`
- Manifest reports paired layout packets reused across levels: `True`
- Belief-policy validation all passed: `True`

## Public Cleanup Notes
- Local absolute paths were replaced with repository-relative paths.
- Dirty working-tree details were omitted from this public tracefile.
- Raw CSV contents were copied unchanged from the recovered trace-run output set.
