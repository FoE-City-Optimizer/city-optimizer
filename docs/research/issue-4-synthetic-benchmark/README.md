# Issue #4 synthetic road connectivity benchmark

Both encodings matched the exhaustive minimum on five feasible tiny cases and proved two other tiny cases infeasible. On a 10×10 four-corner grid, both found checked layouts within 38 ms. Neither proved a minimum within two seconds. These results describe the fixed synthetic model in [issue #4](https://github.com/FoE-City-Optimizer/city-optimizer/issues/4).

## Reproduce

From the repository root on Linux with Python 3.12, run the following commands with assertions enabled (the default).

```bash
cd docs/research/issue-4-synthetic-benchmark
python3.12 -m venv .venv
.venv/bin/python -m pip install -r issue4-requirements.txt
.venv/bin/python issue4.py
.venv/bin/python invalid_model.py
```

The first script prints one JSON record per case and encoding, containing the input rows, selected road coordinates, count, objective lower bound, oracle outcome, first feasible time and total solver wall time in seconds. Coordinates start at the top left. Null road lists mean there was no witness. A null oracle on a tiny case denotes exhaustive infeasibility. The second script exercises solver model validation.

## Board, objective and checks

Each uppercase or lowercase letter labels one filled, fixed rectangle. T is the single Town Hall. Other uppercase letters require an edge-adjacent road (SINGLE), while lowercase letters have NONE demand. Dots are candidate cells and # marks unavailable cells. Minimize the number of selected orthogonal 1×1 roads with all selected roads reachable from the hall. Direct hall contact cannot serve demand. The experiment searches road subsets at fixed building positions.

The tiny oracle enumerates subsets in order of increasing cardinality, stopping at the first accepted subset or exhausting the board. Its cutoff is 16 candidates. The independent checker flood-fills the raw board from the hall, checks occupancy and demand, and rejects disconnected roads. It checks every callback incumbent and the final witness. It shares its board reader with the models and its feasibility predicate with the oracle, so a shared interpretation error is possible.

Ranked parent gives every selected road one predecessor (hall or selected neighbor). Strictly increasing depth on road-to-road arcs excludes isolated cycles. Single-commodity flow supplies units only at hall-adjacent roads. Each selected road consumes one unit; an isolated component cannot satisfy the summed balances. Arc capacity is the number of candidate cells.

## Measurements

Pilot and clean reproduction used Linux x86-64, CPython 3.12.16, OR-Tools 9.14.6206, one worker, seed 1 and a two-second solver limit. The timeout control uses zero seconds. The solver memory setting was 512 MB; process memory was neither capped externally nor measured. Timings exclude model construction. Wall-time limits can change the incumbent and proof status across machines.

| Reproduction case  | Encoding      | First feasible (ms) | Solver wall (s) | Roads | Solver lower bound | Status   |
| ------------------ | ------------- | ------------------: | --------------: | ----: | -----------------: | -------- |
| 6×6 four corners   | Ranked parent |                9.15 |           0.177 |    12 |                 12 | OPTIMAL  |
| 6×6 four corners   | Flow          |                7.35 |           1.937 |    12 |                 12 | OPTIMAL  |
| 10×10 four corners | Ranked parent |               37.08 |           2.001 |    25 |                  0 | FEASIBLE |
| 10×10 four corners | Flow          |               22.64 |           2.000 |    30 |                  0 | FEASIBLE |

The tiny minima were 0 (empty demand), 3 (corridor), 3 (branch), 2 (rectangular footprints) and 4 (tiny four-building grid). The direct-contact and island cases were INFEASIBLE. Negative checker controls reject occupied-road placement, disconnected roads and unmet demand. A malformed footprint returns INPUT_INVALID before solving. An intentionally empty variable domain produces CP-SAT MODEL_INVALID. Both timeout runs returned UNKNOWN with no witness.

The 10×10 optimum is bounded between 17 and 25 roads. The opposite corners are 18 Manhattan steps apart; a path between the two building endpoints requires at least 17 road cells. The checked 25-road witness provides the upper bound. The tiny oracle was skipped on both larger grids. Two runs of one grid shape per size cannot establish a preferred formulation or representative performance.

## Provenance and handoff

The original pilot was based on e78591af0cf845d10b755bfdbf7e146cd8c087e7. All five recovered workspace files matched the original ZIP members byte for byte (ZIP SHA-256 994034dc94da8cc9027128bec0e78dadc3a1798b41632f4fde61bad8a5d84237). The original [run records](issue4-results.jsonl) and dependency pins are preserved. The scripts were formatted and an unused import was removed. The [fresh-environment records](reproduction.jsonl) were generated on main revision 9b5006a7e3e8c1422e135dd20c77229fe32a5162 after PR #82 landed.

For [epic #5](https://github.com/FoE-City-Optimizer/city-optimizer/issues/5), Architecture & Planning can retain both baselines and the tiny oracle/checker, then decide whether to test stronger bounds across a prespecified size and obstacle sweep. Game validity, placement optimization and production engine selection remain outside this experiment.
