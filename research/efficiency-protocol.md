# Benchmarking multi-trit Transformer operations

[Project checklist](../README.md) · [Research method](methodology.md) · [E002 pilot](../experiments/E002_rounding_matvec/README.md) · [Experiment record](../experiments/template/README.md)

**Iterative protocol, 2026-12-31.** [E003](../experiments/E003_accumulator/README.md) establishes accumulator bounds for the pilot. No representation selected. The first proposed timing comparison is a projection with fixed and changing weights. Apply the same reporting rules to the other operations as implementations become available.

## Objectives

1. Establish correctness, range and accuracy before timing. Separate input conversion error, arithmetic error and final rounding.
2. Identify the limiting resource for each operation, shape, device and memory level. Quantify which costs packing or changing the arithmetic could reduce.
3. Isolate three potential advantages separately. Fewer bytes per value, cheaper operations on the same values, and acceptable quality with fewer distinguishable values.
4. Find when any saving survives conversion, communication, backward propagation and the optimizer. Compare maximum feasible batch size, peak memory, time and cost to the same held-out loss. Report inference independently.

## Operation inventory

Give each primitive, backward path and fused implementation its own result row. Derive the final inventory from the model graph and execution trace. Include fallback calls and unattributed time. Mark absent or unsupported paths explicitly.

| Family | What to benchmark | Dimensions or conditions to vary |
| --- | --- | --- |
| Representation | Encode, decode, pack, unpack, rescale, align exponents, round, saturate, convert, transpose and repack after updates | Trit count, block size, tails, alignment, sparsity, scale precision |
| Arithmetic | Add, subtract, negate, multiply, divide, multiply-accumulate, comparison, min/max, sum, dot, square, sqrt, reciprocal sqrt, exp and log | Both operand widths, cancellation, reductions, accumulation precision and order |
| Projections | Matrix-vector, matrix-matrix and batched products for Q/K/V, attention output, feed-forward up/gate/down and vocabulary head. Time forward, input gradient and weight gradient separately | Rows, inner width, output width, transpose, reuse, dynamic weights |
| Embedding and position | Lookup, gather, scatter-add, tied-weight gradient, positional rotations and their backward paths | Vocabulary, repeated indices, sequence length, head size |
| Attention | QKᵀ, scale, mask, softmax, probability × V, backward, fused attention, KV cache append/read and conversion | Context, heads, causal masking, prefill versus single-token decode |
| Other layer operations | Bias, residual, RMSNorm or LayerNorm, activation, gating, dropout and backward, fused variants | Width, fusion, training versus evaluation |
| Output and loss | Logits, log-sum-exp, cross-entropy, gradients, sampling and top-k | Vocabulary, reduction, target distribution |
| Training state | Gradient accumulation, averaging, clipping, loss scaling, optimizer moments, weight decay, update, master-weight refresh, discrete selection and momentum reset | STE, direct updates, state precision, gradient accumulation steps |
| Movement | Same-device copies, cache and DRAM traffic, host-to-device and reverse, staging, synchronization, checkpoint and input I/O. Include collectives only on an actual multi-device setup | Payload, residency, stream concurrency, pinned memory, transfer direction |
| Integration | Fused block, forward, backward, optimizer, complete training step, training to target loss, prefill and decode | Batch, tokens, checkpointing, model size, wall time, quality |

## What to prove first

State the digit domain, scale, exponent range, special cases, rounding mode and reduction schedule in each theorem. Use Lean for reusable claims that could invalidate many kernels. Keep the optimized program and the model performance outside the scope of any theorem that only describes mathematical values.

| Priority | Lean claim | Independent implementation check |
| --- | --- | --- |
| Existing | [Two-plane regrouping](../proofs/TritPlanes.lean) for arbitrary input length with unbounded integers | Direct and split outputs against exact integers |
| 1 | For bounded operands, derive bounds for every partial sum, SIMD lane, intermediate shift and recombination. Prove no overflow under explicit widths | Extremal signs, repeated maximum, cancellation, lane boundaries, tails and one width too small |
| 2 | Encode then decode returns the original valid digit vector. Fixed-length storage has enough distinct codes. Specify unused codes and padding | Exhaust small blocks, include corrupt codes, odd lengths and unaligned starts |
| 3 | Generalize regrouping to arbitrary digit counts, including the cross terms when both operands are split. Specify scale alignment per group | Compare direct, folded and split results, first with common scales, then varying scales |
| 4 | For chosen rounding rules, prove nearest rounding error within half the neighboring gap in range. Derive schedule-specific absolute dot-product error bounds, including product, sum and scale rounding | Exact rational or high-precision reference, halfway and exponent boundaries, subnormals if supported, clipping, FMA versus separate rounding, tree versus serial reduction |

For length K and bounds |w| ≤ A and |x| ≤ B, the triangle inequality gives a bound KAB on any partial sum of distinct products. A signed b-bit accumulator must accommodate the positive maximum, so require 2^(b−1) − 1 ≥ KAB for unrestricted signs. A balanced t-trit accumulator requires (3^t − 1)/2 ≥ KAB. For E002, 4096 × 4 × 40 = 655,360 requires 21 signed binary bits or 13 balanced trits. This calculation alone covers neither scaled intermediates nor the implementation's narrower SIMD lanes.

One counterexample already rules out universal floating-point associativity. Target **bounds on deviation** and specify when exact accumulation followed by one final rounding is feasible. Test optimized code against an independent reference even after the abstract theorem passes. A hardware benchmark cannot prove a universal identity.

## Storage accounting

For N independent values of t trits each, there are 3^(Nt) possible vectors. The smallest fixed-length binary block needs ceil(log₂(3^(Nt))) bits. Round up again for whole bytes. A separate fixed-width field per value costs ceil(t log₂ 3) bits before alignment. A format with unused combinations or reserved codes needs its own accounting.

| Format | Information capacity in bits per value | Example physical layout | Payload for 4,096 values |
| --- | ---: | --- | ---: |
| Binary digit | 1 | 8 per byte | 512 B |
| Single trit | 1.585 | 5 per byte, 243 valid codes | 820 B |
| Single trit | 1.585 | 2-bit field | 1,024 B |
| Two trits | 3.170 | 4-bit combined code | 2,048 B |
| Two trits | 3.170 | 1 byte per combined code | 4,096 B |
| Two trits | 3.170 | 1 byte per plane | 8,192 B |
| Ten trits | 15.850 | 16-bit field | 8,192 B |
| Twenty trits | 31.699 | 32-bit field | 16,384 B |
| FP32 | 32 storage bits | 32-bit field | 16,384 B |

One trit has a capacity of about 0.198 bytes. Five-trit packing uses 0.2 bytes per trit in full blocks. Twenty trits fit in four bytes but cannot encode every FP32 bit pattern. Twenty-one trits have enough states for that mapping. Equal capacity does not imply matching range, exact values or rounding.

For each physical tensor record payload, per-block scales, indices, padding, alignment, headers and temporary buffers. For instance, a 2-byte scale per 256 weights adds 32 B to 4,096 weights. Separately report peak live allocations, allocator reservations, persistent checkpoint size and bytes actually transferred at each level.

## Work, traffic and time

Keep **useful work**, **executed operations** and **traffic** in separate columns. For dense Y = XW with X shaped M × K and W shaped K × N, the conventional work count is 2MKN FLOPs, counting a floating multiply-add as two. Summing K products from the first product gives MN(2K−1) scalar operations. Use the first convention consistently for dense-equivalent comparisons. Count real floating-point work separately from integer multiply-adds, sign selections, shifts, lookups, comparisons and packing instructions. Record vector width and active lanes. Use elements/s, rows/s or tokens/s where FLOPs poorly describe the work.

- **Logical traffic** for a single read of each input and one overwrite of Y is MK·bytes(X) + KN·bytes(W) + MN·bytes(Y), using bytes per element. Include metadata, any read of old Y, temporaries and extra passes separately.
- **Arithmetic intensity at level L** = executed FLOPs / bytes read and written across L. For integer work use clearly defined integer operations per byte. Useful dense-equivalent work / byte can compare algorithms but cannot be paired with an FP32 hardware ceiling for an integer kernel.
- **Rates** = work / elapsed seconds and bytes / elapsed seconds. Record the scope of both denominators. Report GB/s using decimal bytes and memory capacity in MiB or GiB. Distinguish logical effective bandwidth from counter-measured traffic.
- **Calibration** on each device and thread count measures sustained streaming bandwidth, cache bandwidth, same-dtype compute throughput and host-link bandwidth/latency. Use a matching instruction mix for integer or mixed kernels. Record theoretical peaks separately. Leave a roof unclassified if no defensible matching ceiling exists.
- **Roofline prediction** for work F, traffic Q, compute rate P and bandwidth B gives compute time F/P, movement time Q/B, crossover intensity P/B and rate ceiling min(P, B × F/Q). These are idealized estimates using matched units. With overlap the slower path can dominate. Real dependency chains and stalls add time.

### Worked estimate from E002

For one 4,096 × 4,096 projection the common dense count is 33,554,432 operations. The figures below assume one logical pass over each tensor, no scale metadata and overwrite of a 4-byte output element. These are layout calculations only.

| Path | W / x / y bytes per element | Logical bytes | Dense-equivalent operations per logical byte |
| --- | --- | ---: | ---: |
| FP32 | 4 / 4 / 4 | 67,141,632 | 0.500 |
| Two separate byte planes | 2 / 1 / 4 | 33,574,912 | 0.999 |
| Combined byte | 1 / 1 / 4 | 16,797,696 | 1.998 |

E002 did not measure DRAM bytes, hardware instruction counts, overlap or sustained ceilings. Its timings leave the bottleneck undetermined. The next test should vary reuse and storage independently.

### Timing boundaries

Measure synchronized wall time from inputs ready to results usable. Also record the device-resident kernel, conversion and packing, host launch, transfers per direction, waits and synchronization. Record input loading and checkpoint I/O separately and include them in the corresponding end-to-end run. Use a device timeline for overlap and dependencies. Report total communication duration, overlap and the portion exposed on the critical path. Avoid summing overlapping events or adding DRAM time a second time to kernel time. Compute-only time inside a kernel is generally an estimate. Use resident, transfer-only and combined controls to test it.

## Proposed first comparison

1. Start with E002's single CPU thread, K = 4096, N = 256 and 4096. Sweep M = 1, 8, 64 and 256 for reuse. Include one irregular shape (K = 4093, N = 257) in tail-safe kernels only. Separately test all-core CPU and GPU when supported. Cap allocations in advance.
2. Keep values identical first. Compare optimized FP32, direct INT8, separate byte planes, and matched 4-bit combined versus two 2-bit planes. Match activation and output widths, scales, prepacking and total bytes within each pair. Include optimized FP16 or BF16 where supported. Record TF32, FMA, fast-math and accumulation modes. Test the numerical format and the implementation independently.
3. Run prepacked resident, rotating buffers exceeding cache, and changed weights including repacking. Vary one factor per pair. Use fixed seeds, uniform, sparse, skewed and cancellation-heavy inputs, then captured training distributions. Test both exact-domain inputs and real-valued inputs with conversion costs. Freeze error tolerances before the latter.
4. Check every exact output against a wide integer reference. Require zero mismatches and no unexpected overflow. For approximate paths record maximum absolute error, relative error away from zero, error percentiles, saturation and lost updates. Reject accuracy failures from speed claims.
5. Record commit, build flags, libraries, power mode, clocks, temperature, affinity, threads, streams and competing load. Separate first-use compilation and allocation. Preallocate steady-state buffers, warm up to stable timings, randomize paired order and synchronize asynchronous work. Proposed starting budget is five independent process runs with 30 timed blocks per configuration per run, batching short operations above timer noise. Retain raw results and exclusions. Run profilers separately from timing.
6. Report median, interquartile range, p95 and paired speed ratios with 95% confidence intervals resampled by independent run. Increase independent runs if resolution is poor. Predeclare a practical effect size before timing. Require accuracy and a confidence interval clearing that margin for a win. Otherwise record uncertainty or a regression.
7. Repeat for backward and optimizer paths, then a fused block. Weight gradients multiply activations by output gradients. Their behavior can differ from projections using stored weights. Record full-step time directly. Compare training and deployment using the [cost plan](ternary-economics.md#decision).

## Decisions by bottleneck

Use counter evidence plus a controlled change in traffic, reuse or work. A low measured rate alone cannot identify the limiting resource.

| Evidence | Research implication and next control |
| --- | --- |
| DRAM or cache bandwidth near the relevant sustained ceiling, faster when physical traffic falls | Prioritize packing, fusion and cache reuse. Compare equally compact binary codes. Measure the unpacking penalty. |
| Compute pipelines near their matched ceiling, faster when arithmetic work falls at fixed traffic | Compare direct products, signed sums and lookup costs. Check whether the number of plane pairs overwhelms savings. |
| Transfers or communication dominate the critical path | Keep representations packed across the link, batch transfers, overlap work and retime with device-resident data. |
| Launch, latency, dependency, imbalance or synchronization dominates | Test fusion, larger batches and scheduling first. Defer radix-specific optimization until it affects the critical path. |
| Capacity limit or mixed evidence | Report the largest feasible workload separately. Mark ambiguous bottlenecks unresolved and collect a discriminating control. |

Prioritize by fraction of step time affected. If a serial fraction f improves by a factor s, projected step speedup is 1 / ((1 − f) + f/s) with other work unchanged. Measure the actual step before scaling. Stop a candidate when a matched binary control wins on accuracy, cost and capacity for the target workload.

## Method references

- [Williams, Waterman and Patterson, Roofline §3](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/Archive/EECS-2008-134.pdf#page=3) defines work per DRAM byte. [STREAM](https://www.cs.virginia.edu/stream/ref.html) describes sustainable bandwidth measurements.
- [NVIDIA Compute Triage](https://docs.nvidia.com/nsight-compute/ComputeTriage/) covers memory levels, pipelines and counter interpretation. [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html) covers timing, bandwidth and overlap.
- [PyTorch benchmark utilities](https://docs.pytorch.org/docs/main/benchmark_utils.html) describe warmup, thread control and synchronization. The proposed shapes and repeat counts are project choices.
