# Experiments

[Project checklist](../README.md) · [Protocol](../research/efficiency-protocol.md) · [Lean proofs](../proofs/README.md)

| ID | Research question | Evidence |
| --- | --- | --- |
| [E001](E001_weight_update/README.md) | Does a small weight update survive rounding? | Worked fractions. Implementation pending. |
| [E002](E002_rounding_matvec/README.md) | Does regrouping preserve a dot product, and what does it cost? | [Rounding checks](E002_rounding_matvec/check_rounding.py), [benchmark](E002_rounding_matvec/bench_matvec.py) and [timings](E002_rounding_matvec/results.txt) |
| [E003](E003_accumulator/README.md) | What accumulator width covers every allowed input? | [Lean proof](../proofs/Accumulator.lean), [CPU checks](E003_accumulator/check_accumulator.py) and [observations](E003_accumulator/results.txt) |

## Reproduction

Run from the repository root. The rounding check uses Python's standard library. The two CPU runs also require Windows x64, AVX2, MinGW g++ on PATH, NumPy and threadpoolctl. Both load the same [AVX2 kernel](shared/trit_matvec.cpp) through a [temporary build](shared/kernel.py).

```powershell
python -B -m experiments.E002_rounding_matvec.check_rounding
python -B -m experiments.E002_rounding_matvec.bench_matvec
python -B -m experiments.E003_accumulator.check_accumulator
```

These commands print fresh observations and preserve the archived results.

## Adding an experiment

Create a new folder named `E004_short_name` using the next available ID. Copy the [report template](template/README.md) into it as `README.md`. Record the question, assumptions, commands and outcome there. Keep experiment-specific code and raw observations beside the report. Preserve earlier results when repeating a run. Use `shared/` for code used by multiple experiments and `proofs/` for Lean modules. Add the report to this index and the relevant project checklist entry.
