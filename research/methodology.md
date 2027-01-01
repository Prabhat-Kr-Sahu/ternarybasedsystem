# How we test the idea

[Current task list](../README.md) · [FP32 comparison](precision-baseline.md) · [Reading plan](reading-plan.md) · [Experiment record](../experiments/template/README.md)

## Before selecting a representation

**0A · Establish the comparison.** Treat FP32 as the high-precision reference for this project. Use exact values to check both systems. Compare formats under the same storage budget, then find the smallest tested representation meeting the same numerical targets. An unfavorable result for ternary still completes this stage if the evidence is clear.

**0B · Review the evidence.** Read the full works in the reading plan. Compare their assumptions with the baseline and document which results transfer to our training problem. Revisit 0A for any promising new format before making a selection.

**1a · Draft the formats.** Link the baseline and review notes. Specify radix, digit layout, scaling, intermediate widths, rounding, underflow, overflow and exceptional values. Leave component-specific widths provisional until stage 5.

**Mathematical checks.** The [Lean proof](../proofs/TritPlanes.lean) covers two-plane regrouping with exact integers. Use the [proposed proof order](efficiency-protocol.md#what-to-prove-first) to address finite widths, encoding and rounding as the formats take shape. State assumptions for each theorem. Keep proof status separate from implementation tests and training results.

## Binary hardware feasibility

The [benchmark protocol](efficiency-protocol.md) defines the operation inventory, storage accounting, timing boundaries and evidence for classifying bottlenecks. Use the [pilot](../experiments/E002_rounding_matvec/README.md) for hypotheses only.

**1b · Review implementation options after the literature review and format design.** Use the CPU, memory and any GPU available at that time. Keep custom hardware outside the project's requirements.

1. Compare a straightforward integer encoding with packed trits. Describe how each stores values and performs a dot product and a weight update while preserving the specified ternary rounding and overflow rules.
2. Estimate storage and peak working memory for the first small training run, including unpacked buffers, accumulators, gradients and optimizer state. Identify conversion costs and any operation that would require a fallback.
3. Record which approach can run within the available resources, what remains uncertain and how to test it. If neither fits, revise the format or experiment size before building the engine. Reserve performance claims for stage 6 measurements.

## After selecting a representation

We need three separate answers, in order.

1. **Correctness** — Does the arithmetic follow the rules we specified?
2. **Learning** — Does a model trained under those rules learn and generalize?
3. **Efficiency** — At comparable quality, what does it cost to store, train and run?

Success on one question leaves the next one open. A small model can demonstrate feasibility at its own scale. A claim about a large model needs results at that scale.

## What counts as ternary throughout?

For every model operation, specify the input, intermediate and output formats, rounding rule and overflow behavior. Include initialization, embeddings, attention, normalization, residuals, nonlinear functions, loss, gradients, optimizer state, weight updates and inference caches. A one-trit weight is one option. Wider values can use multiple balanced digits.

Binary hardware may emulate these rules. A reference calculation may use exact fractions or floating point to check a result. Keep it separate from the values fed back into the model. A floating-point master weight, lookup calculation or optimizer update in the training path makes that run **hybrid**. Label it and record where the substitution happened. Reporting metrics, file handling and loop counters are outside the model arithmetic.

## Repeat this loop

1. **Ask one question.** Copy the [record](../experiments/template/README.md). Choose one variable to change and write the expected result before running.
2. **Set the comparison.** Use exact arithmetic for numerical tests. For learning, run a conventional floating-point baseline first. Record the allowed error or quality loss in advance.
3. **Run both cases.** Hold unrelated settings fixed. Save commands, inputs, versions, seeds, raw results and exceptions. Mark hand calculations, simulations and hardware measurements separately.
4. **Decide.** Advance when the check passes. If it fails, find the first divergence and change one thing. If the baseline fails or evidence is missing, mark the comparison inconclusive. Preserve the original record when revising a test.
5. **Update the [checklist](../README.md).** Link the evidence and write the next question. If repeated fixes require wider arithmetic than planned, report the cost or narrow the claim.

## Checks at each stage

| Stage | How to check | If the check fails |
| --- | --- | --- |
| 1c | Compare encoded results with exact fractions rounded once at each specified boundary. Include zero, signs, ties, carries, limits and overflow. Require exact agreement with the rules. | Fix the representation or rounding rule before evaluating learning. |
| 2 | Compare each operation and gradient with its reference. Record maximum absolute error, unexpected zeros and overflows. For attention, check the top match and the sum of probabilities. Set an error budget per operation before testing. | Isolate rounding, approximation and accumulator errors with separate tests. |
| 3 | Use a repeating sequence such as ABCABC. Verify the baseline learns it. Require the ternary model to predict every transition correctly from each starting symbol. Trace one forward pass, backward pass and update for hidden conversions. | Check for zeroed updates, clipped sums and incorrect gradients. This test measures learning mechanics only. |
| 4 | Freeze the tokenizer, data split, architecture, examples and order, token budget, optimizer settings and paired seeds. Compare held-out cross-entropy in nats per token. Record the allowed gap and run count before training. | If results vary across seeds, show the spread. Diagnose before changing the training budget. |
| 5a | Start with a working wider ternary model. Reduce one width at a time on validation data. Recheck selected widths together. | Restore the last working widths and test interactions. Record the smallest passing width **tested** for this setup. |
| 5b | Compare vocabularies and embedding widths on identical raw text. Evaluate the final selection on untouched text. | Separate tokenizer changes from embedding and output-head changes. |
| 6 | Report packed bytes including scales and padding, peak training and inference memory, and tokens per second on named hardware with matched workloads. Measure energy only if instrumentation is available. | Report any trade-off. Emulation speed cannot establish speed on hypothetical ternary hardware. |

**Decisions to defer** include the final number format, per-component trit counts, acceptable language-quality gap and target hardware. Set each before the experiment that depends on it. Keep a standard Transformer as the proposed first control so a change in architecture does not obscure the effect of arithmetic.

## Later experiments

Use the [two hypotheses and cost plan](ternary-economics.md) to keep the stage 2 operation benchmark, stage 4 training pilot and stage 6 decision separate. Reusing a pretrained checkpoint answers a deployment question and cannot serve as the from-scratch training control.

**5a · Range and precision.** Profile early, middle and late training and inference. Record tensor magnitude percentiles, peaks, zero counts, overflow, underflow and nonzero updates lost when added to a weight. Include products, sums, gradients and optimizer moments. Hold coefficient width fixed when changing exponent range and vice versa. Then compare fixed-budget layouts. Use validation loss to judge which changes matter.

**5b · Vocabulary and embeddings.** First vary vocabulary size within one tokenizer family at fixed embedding width and format. Next freeze tokenization and vary trits per embedding coordinate. Finally test interactions. Record vocabulary size, tokens per byte, embedding and output bytes, weight sharing, candidate scores per step, total decoding steps and time per byte. Compare held-out bits per byte on the same losslessly tokenized text with consistent boundary handling. Per-token loss alone cannot compare different segmentations.

**6 · Resource hypothesis.** Use FP32 as a numerical reference. For efficiency compare against a well-supported binary mixed-precision training setup on the same device. Where feasible, include a low-precision binary control with comparable storage to separate the effect of using fewer bits from the effect of changing radix.

Choose a held-out loss target, time limit and memory cap before the runs. Report time to target, peak memory and quality at the time limit. Include packed and unpacked buffers, optimizer state, conversion time, training text consumed and variation across seeds. Record missed targets. Report inference separately. A negative efficiency result leaves a successful feasibility demonstration intact.
