# E___ — Short question

[Checklist](../../README.md) · [Method](../../research/methodology.md)

**Status** — Planned / running / passed / failed / inconclusive

## Before running

- Question and prediction
- One variable to change
- Reference and settings held fixed
- Formats, widths, rounding points and overflow behavior
- Metric, pass threshold and reason for the threshold
- Data split, seeds and run budget where applicable
- Relevant theorem, assumptions, proof status and independent correctness check

## Performance comparisons

Use the [benchmark protocol](../../research/efficiency-protocol.md) for timing studies. Record unavailable counters as unknown. Omit this section for purely mathematical examples.

| Record for each implementation and shape | Value or raw evidence |
| --- | --- |
| Device, dtype, layout, threads, clocks, software, flags, seed and cache condition | |
| Matched control, accuracy gate, practical speed margin, warmup and independent repetitions | |
| Payload, metadata, temporary and peak live bytes | |
| Useful work, executed floating and integer operations, instructions, bytes by memory level | |
| Intensity by level, calibrated ceilings, projected compute and movement times | |
| Kernel, conversions, transfer direction, overlap, exposed communication, waits and total wall time | |
| Throughput, bandwidth, median, IQR, p95, paired speed ratio and uncertainty | |
| Bottleneck, supporting counters, controlled change and share of step time | |

## Evidence

Record the date, revision, environment, commands and links to raw outputs. Identify any non-ternary operations and whether their outputs entered the model.

| Case | Expected | Observed | Evidence |
| --- | --- | --- | --- |
| Reference | | | |
| Candidate | | | |

## Decision

- Advance, revise or pause, with the reason
- What this result supports and what remains unknown
- Next question and link to the [updated checklist](../../README.md)
