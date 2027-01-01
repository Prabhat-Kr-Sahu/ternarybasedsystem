# Lean proofs

[Project checklist](../README.md) · [Experiment index](../experiments/README.md)

| Module | Scope | Related experiment |
| --- | --- | --- |
| [TritPlanes.lean](TritPlanes.lean) | Regroup two trit planes under exact integer arithmetic for any row length | [E002](../experiments/E002_rounding_matvec/README.md) |
| [Accumulator.lean](Accumulator.lean) | Bound partial sums, prove necessary and sufficient widths and check lane capacities | [E003](../experiments/E003_accumulator/README.md) |

The second module imports the first. From the repository root in a fresh PowerShell session with Lean 4.12.0 on PATH, place the compiled module in a temporary directory.

```powershell
$env:LEAN_PATH = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))).FullName
lean -o "$env:LEAN_PATH\TritPlanes.olean" proofs/TritPlanes.lean
lean proofs/Accumulator.lean
```

The theorems describe mathematical integers. Test each implementation against an independent reference as well.
