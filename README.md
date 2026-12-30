<img src="assets/icon.svg" width="64" height="64" alt="">

# 1bit llm

**Core objective** — Can balanced ternary make better use of the binary hardware we already have? Test whether it reaches the same held-out quality with fewer resources, or learns more under the same memory and time limits.

**Test application** — Adapt an existing Transformer architecture, initialize it from scratch, train it and generate text using balanced ternary arithmetic throughout. Each digit (a *trit*) is −1, 0 or +1. Different operations may need different numbers of trits.

## Two hypotheses to test

1. **Multi-trit computation** — Can processing or packing the digits of a weight reduce the cost of a complete operation on available hardware at comparable accuracy?
2. **End-to-end learning** — Can a Transformer trained from scratch with balanced ternary arithmetic throughout reach the agreed quality target within budget? What does it cost compared with a conventional run?

The [experiment and cost plan](research/ternary-economics.md) separates training from the decision to reuse and quantize an existing checkpoint. A successful arithmetic test alone cannot justify a large training run.

## Three research questions

1. **Design** — Which representations and arithmetic rules can express each operation? Document the choices and prior work. Consider Lean for the mathematical checks.
2. **Investigation** — What range and precision does each component actually require? Test these separately during training and inference.
3. **Feasibility and efficiency** — Can a complete model learn and generate under those rules? A working, audited training run establishes feasibility. A matched comparison measures any resource advantage.

[Thirteen questions and worked examples](research/ternary-guide.md) · [How we test the idea](research/methodology.md)

## Where we are

**Current question** — Which published benefits apply to training, which apply to serving a finished model, and what range and precision does each operation need?

**Next task** — Work through the [paper review](research/reading-plan.md), using the [FP32 comparison](research/precision-baseline.md) as a reference.

**Hardware constraint** — The implementation must run on available binary hardware. Evaluate feasibility in stage 1b, after drafting the numerical formats. No custom hardware is assumed.

**Evidence so far** — The FP32 comparison includes 91 exact inputs. A [Lean proof](proofs/TritPlanes.lean) covers two-trit dot products of any length with exact integer arithmetic, including 4,096 inputs. The [research notes](research/ternary-economics.md#published-evidence) compare three papers against both hypotheses. We have yet to measure training cost, speed or model quality, or select a format.

## Research checklist

Work from the top. Each row ends with the evidence we need before moving on. The [methodology](research/methodology.md) explains how to run a comparison and what to do if it fails.

| Stage | Question | Evidence to move on |
| --- | --- | --- |
| 0A · FP32 comparison | What does each trit buy in range and precision? | A comparison at equal storage and at equal error, with limitations |
| **0B · Literature** | What has been demonstrated and what still needs testing? | A review note for every source and a synthesis of design options |
| 1a · Format design | Which numerical rules should we test? | Candidate formats and exact reference examples |
| 1b · Hardware feasibility | Can we implement those rules on the binary hardware available to us? | An implementation plan with resource estimates and a decision to proceed or revise |
| 1c · Arithmetic | Does the implementation follow the selected rules? | Passing arithmetic tests |
| 2 · Operations | Can the operations in a Transformer use these numbers? | Error and overflow reports for the forward and backward operations |
| 3 · Learning | Can the training loop learn without hidden floating-point updates? | A tiny model learns a known pattern and passes an arithmetic audit |
| 4 · Language | Does a small language model learn on real text? | Matched baseline and ternary runs on held-out text |
| 5 · Precision | Where can we remove trits without losing too much quality? | A tested width for each component and a combined run |
| 6 · Efficiency | What do we save in practice? | Measured storage, memory and runtime at comparable quality |

### Tasks

- [x] Define the research question and the comparison method.
- [x] Write down the expected result for one update before building anything.
- [x] **0A.1** Establish the FP32 reference and check the first two example layouts.
- [x] **0A.2** Complete the initial [range, error and storage comparison](research/precision-baseline.md) and record where the example layouts win or lose.
- [ ] **0B.1** Work through the [reading plan](research/reading-plan.md) in depth and record the evidence for each source.
- [x] **0B · Focused check** Trace the two-trit decomposition and distinguish published decoding results from training evidence.
- [ ] **0B.2** Reconcile conflicting results, identify missing evidence and revise the comparison if the literature suggests better candidates.
- [ ] **1a** Use both reports to draft candidate formats, rounding and overflow rules. Evaluate Lean for proving range, rounding and accumulator bounds.
- [ ] **1b** Complete the [binary hardware feasibility review](research/methodology.md#binary-hardware-feasibility). Select a feasible implementation or revise the design.
- [ ] **1c** Develop reference arithmetic, then run [E001](research/E001-weight-update.md) and boundary tests against the agreed rules.
- [ ] **2** Check dot products, residuals, normalization, attention, loss and their gradients. [Compare the same weights](research/ternary-economics.md#h1) using direct integer products, separate trit planes and packed codes.
- [ ] **3** Train on a tiny predictable sequence and trace one complete training step.
- [ ] **4** Run the [matched training pilot](research/ternary-economics.md#h2) on the same text. Audit all numerical operations and record cost to reach the quality target.
- [ ] **5a** Measure range and resolution separately by component. Vary one width at a time, then retest the selected widths together.
- [ ] **5a** Compare [remedies for lost weight updates](research/E001-weight-update.md#later-test-for-lost-updates) in binary and ternary, including their resource costs.
- [ ] **5b** Investigate tokenizer vocabulary, embedding precision and output scoring together on the same text.
- [ ] **6** Compare training and deployment costs, including post-training quantization where applicable. [Decide whether to scale](research/ternary-economics.md#decision).

Keep this page as the single task list. After each experiment, link its record beside the task, update the current question and name one next action. A failed test still deserves a record.
