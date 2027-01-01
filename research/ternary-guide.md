# Balanced ternary in language models

[Research dashboard](../README.md) · [Experiment design](methodology.md)

## Index

Each number matches a highlighted passage. The quoted lines identify the earlier section. The explanation below each excerpt incorporates corrections. In the examples, `+` means positive one, `−` means negative one and `0` means zero. An adjacent pair like `+−` is a pair of digits.

1. [Reading a ternary float](#q1)
2. [Why a weight update vanishes](#q2)
3. [What the two integer-training papers teach](#q3)
4. [Tokenizer, vocabulary, embeddings and cost](#q4)
5. [Twenty trits and four bytes](#q5)
6. [Training from scratch on binary hardware](#q6)
7. [FP32 rounding and remedies](#q7)
8. [Accumulators and the 4,096-term example](#q8)
9. [Two trits in plain decimal](#q9)
10. [The three research questions](#q10)
11. [Lean and mathematical correctness](#q11)
12. [Checking the 15 + 5 and 16 + 4 comparison](#q12)
13. [Why one third terminates](#q13)

## Q1

### Reading a ternary float

> Architecture discussion, §4, option B — “Ternary floating-point representations have already been explored in computer arithmetic research.”

Read [Douglas Jones, §1.3, Floating Point Numbers](https://homepage.cs.uiowa.edu/~jones/ternary/numbers.shtml#%23floating:~:text=Floating%20Point%20Numbers), especially the **Balanced floating-point examples** table. This is a teaching note. Its example word has 9 exponent trits followed by 18 fraction trits. Those sizes are a choice. We can demonstrate the same idea with just 2 and 3.

**Value = signed fraction × 3 raised to the exponent.** The fraction sets the digits and the exponent moves the ternary point. There is no additional minus sign to store. Read this miniature word from left to right.

```text
  exponent     fraction
     +−          +−0
```

| Part | Digit values | Decimal meaning |
| --- | --- | --- |
| Exponent | (+1 × 3) + (−1 × 1) | 2 |
| Fraction | (+1 × 1/3) + (−1 × 1/9) + (0 × 1/27) | 2/9 ≈ 0.222222 |
| Scale | 3² | 9 |
| Value | (2/9) × 9 | 2 |

Keep the same fraction and change only the exponent.

| Exponent trits | Exponent | Fraction | Value |
| --- | ---: | --- | ---: |
| `0−` | −1 | `0.+−0` | 2/27 ≈ 0.074074 |
| `00` | 0 | `0.+−0` | 2/9 ≈ 0.222222 |
| `0+` | 1 | `0.+−0` | 2/3 ≈ 0.666667 |
| `+−` | 2 | `0.+−0` | 2 |

**Normalization** puts a nonzero digit in the first fraction position when the exponent permits it. For example, `0.0+0 × 3²` and `0.+00 × 3¹` both equal 1. The second leaves another useful position for detail. Zero and the endpoints need their own rules.

**Correction to the note.** A nonzero leading balanced digit does not guarantee magnitude at least 1/3. The next digit can subtract. Our normalized `0.+−0` already gives 2/9, less than 1/3. With three fraction trits the minimum positive normalized fraction is `0.+−−` = 5/27. The limit as the number of digits increases is 1/6.

**Why our earlier formula looks different.** Read `+−0` as the integer 6. Jones puts the point before all three trits, giving 6/27. Our [comparison](precision-baseline.md) puts the point after the first trit, giving 6/9. To store 2, Jones uses (6/27) × 3², and our convention uses (6/9) × 3¹. The exponent changes by one. At a fixed exponent width, this also shifts the endpoints of the range.

**Balanced** describes signed digits. **Biased** describes storing an exponent with a fixed offset. For example, a stored binary32 exponent of 130 means 130 − 127 = 3 for a normal value. An exponent can instead be a balanced integer as above. See [Jones, Biased Numbers](https://homepage.cs.uiowa.edu/~jones/ternary/numbers.shtml#biased) and [Balanced Ternary](https://homepage.cs.uiowa.edu/~jones/ternary/numbers.shtml#balanced).

[Back to index](#index)

## Q2

### Why a weight update vanishes

> Architecture discussion, §6 — “However, if our weight format stores only three fractional trits, that update could disappear through rounding.”

In this [fixed-point example](../experiments/E001_weight_update/README.md) the point stays put. Compute the new weight exactly first. Round only when storing it.

| Quantity | Balanced ternary | Exact value | Decimal approximation |
| --- | --- | ---: | ---: |
| Initial weight | `0.+000` | 1/3 | 0.333333333 |
| Learning rate | `0.0+` | 1/9 | 0.111111111 |
| Gradient | `0.0+` | 1/9 | 0.111111111 |
| Amount to subtract | `0.000+` | 1/81 | 0.012345679 |
| New weight | `0.+00−` | 26/81 | 0.320987654 |

With three fractional trits, the spacing is 1/27. The two nearest choices surround the target.

| Stored value | Decimal | Distance from 26/81 |
| --- | ---: | ---: |
| `0.+0−` = 8/27 | 0.296296296 | 2/81 ≈ 0.024691358 |
| `0.+00` = 9/27 | 0.333333333 | 1/81 ≈ 0.012345679 |

The closer choice is the **old weight**. Four fractional trits can store the exact result. A decimal analogy is storing 1.00 − 0.004 = 0.996 to two decimal places. It goes straight back to 1.00. Repeating that update from the rounded value loses it every time unless we remember the discarded amount.

[Back to index](#index)

## Q3

### What the integer-training papers teach

> Architecture discussion, §6 — “There is also existing research demonstrating that neural networks can be trained entirely with integer arithmetic…”

**[NITI, §3.1](https://arxiv.org/pdf/2009.13108#page=3)** asks how to train using integer operations when values in different layers have very different sizes. It pairs low-width integers with scaling exponents. [§§3.3–3.4, Algorithm 2](https://arxiv.org/pdf/2009.13108#page=5) describe the update and how to narrow wider results. The authors report that straightforward updates often hit the limits or collapse to zero. Their approach controls the update size and uses discarded bits for pseudo-stochastic rounding. [§3.5](https://arxiv.org/pdf/2009.13108#page=6) addresses the loss computation. The paper distinguishes conversion of initial input data from training arithmetic.

**[Is Integer Arithmetic Enough for Deep Learning Training?, §§3.1–3.3](https://arxiv.org/pdf/2207.08822#page=3)** asks how to preserve the learning trajectory while mapping tensors to fixed point. It aligns exponents, uses stochastic rounding and studies the resulting gradient noise in [§4](https://arxiv.org/pdf/2207.08822#page=6). [§5, page 8](https://arxiv.org/pdf/2207.08822#page=8) reports integer classification experiments using INT8 layers and INT16 SGD. The Vision Transformer experiment fine-tuned a pretrained model and retained floating-point attention softmax. That distinction limits the claim we can make about Transformers.

**Try the idea on Q2.** The target 26/81 is between 24/81 and 27/81. Choose 24/81 with probability 1/3 and 27/81 with probability 2/3. The expected result is (24 + 2 × 27) / (3 × 81) = 26/81. Individual steps are noisy. This is an illustration of ideal stochastic rounding, not a reproduction of NITI's approximation. Compare it later with keeping extra trits and saving discarded updates. Neither paper demonstrates end-to-end base-3 language-model training.

[Back to index](#index)

## Q4

### Tokenizer, vocabulary, embeddings and cost

> Architecture discussion, §7 — “Ternary embeddings”

The tokenizer maps text to token IDs. The embedding table maps each ID to a learned vector. A dense output head scores the vocabulary and a decoding step chooses one next token. A larger vocabulary increases the number of scores per step. It can also shorten the sequence required to express the same text.

For example, imagine 10 steps with 10,000 scores per step versus 6 with 20,000. The second uses fewer steps but computes 120,000 scores rather than 100,000. This count omits the Transformer body. With dimension d and vocabulary V, the table contains V × d entries, a lookup reads d entries, and the usual dense output projection takes roughly V × d multiply-accumulates per step. Tying weights shares storage while the output scoring work remains.

Ternary digits can encode many identities. The quality of learned relationships between tokens is a separate empirical question. In [stage 5b](methodology.md#later-experiments), hold text constant and compare token count, embedding and head bytes, generation time per byte and held-out bits per byte. See [Attention Is All You Need, §3.4](https://arxiv.org/pdf/1706.03762#page=5) and [Scaling Laws with Vocabulary, §2.2](https://arxiv.org/pdf/2407.13623#page=4).

[Back to index](#index)

## Q5

### Twenty trits and four bytes

> Architecture discussion, §8A — “Twenty trits contain approximately 31.7 bits of information.”

**Storage** can be equal. A 20-trit word has 3²⁰ = 3,486,784,401 possible digit strings. This exceeds 2³¹ and fits below 2³². It takes 32 whole bits for a packed, individually addressable fixed-width code. A million such words occupy four million bytes, the same as a million FP32 words before overhead.

**Capacity** differs. Those strings use 81.18% of binary32's possible bit patterns. The maximum information is 31.699 bits per word. Even ideal packing of large groups could save only about 0.94% against 32 bits if every trit string must be supported. Using two binary bits per trit instead costs 40 bits per word.

**Numerical accuracy** depends on which values those codes stand for. Twenty-one trits can label all FP32 bit patterns as indices. Ordinary finite base-3 fractions still cannot represent 1/2 exactly. The [22-trit calculation](precision-baseline.md) concerns a specific family and a rounding bound. None of those counts measures how much a model can learn.

[Back to index](#index)

## Q6

### Training from scratch on binary hardware

> Architecture discussion, §8B — “Radix economy does not prove ternary hardware is universally superior.”

Yes, binary hardware can execute a software definition of ternary arithmetic. For example, a binary integer can hold coefficient 6 and another can hold exponent 2. The numerical rules specify how to interpret them and when to round. A faithful implementation must also apply those rules to activations, gradients and optimizer state. A hidden FP32 master weight would make the training experiment hybrid.

The [feasibility review](methodology.md#binary-hardware-feasibility) stays at 1b. We have not established the speed, memory use or trainable scale on the available machine.

[Back to index](#index)

## Q7

### FP32 rounding and remedies

> Architecture discussion, §8C — “Native ternary arithmetic still involves rounding”

FP32 also rounds. For ordinary IEEE arithmetic the common default is nearest, with exact ties resolved toward an even last digit. For example, 1 + 0.00000004 rounds back to 1 in FP32. The next larger FP32 value is about 1.0000001192. The update is itself representable to good accuracy. It disappears when combined with a much larger value.

The arithmetic operation ordinarily handles rounding automatically. Training software can also choose a wider accumulator, keep a wider copy of the weights, or save the discarded remainder. Loss scaling can prevent small gradients becoming zero early. It cannot by itself recover an update discarded during final storage. Underflow near zero and loss of a small increment at a large weight are distinct.

See [IEEE arithmetic, §2.1.1](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html) and [Mixed Precision Training, §§3.1–3.3](https://arxiv.org/pdf/1710.03740#page=2). A wider ternary copy is an option to test, with a memory cost.

[Back to index](#index)

## Q8

### Accumulators and 4,096 terms

> Architecture discussion, §9 — “We can determine the exact accumulator width required for certain operations before conducting any experiments.”

An accumulator is the running total. Start at zero. Multiply one pair of inputs, add the product to the running total, then continue. Here all inputs and products fit in one trit.

| Step | Inputs | Product | Total after addition |
| --- | --- | ---: | ---: |
| 1 | +1 × +1 | +1 | 1 |
| 2 | −1 × −1 | +1 | 2 |
| 3 | 0 × +1 | 0 | 2 |
| 4 | +1 × −1 | −1 | 1 |

The total reaches 2 even though the final answer is 1. Clipping at 1 in step 2 would give the wrong answer, 0. A wider accumulator protects intermediate sums.

With 4,096 pairs of **single-trit inputs on both sides**, each product lies between −1 and +1. Every integer from −4,096 through +4,096 is possible, including zero. The maximum magnitude of n balanced integer trits is (3ⁿ − 1) / 2. Eight trits reach 3,280 and nine reach 9,841. Thus nine suffice and eight cannot. On binary hardware the same 8,193 outcomes require at least 14 bits. Packing all nine-trit strings requires 15 bits. The result is a correctness bound, not proof of a memory advantage.

For wider inputs, bound the sum again. If magnitudes are at most A and B, the worst-case magnitude for N products is N × A × B before any bias or rescaling. See [NITI, §3.4](https://arxiv.org/pdf/2009.13108#page=5) for a practical example of wider intermediate results.

[Back to index](#index)

## Q9

### Two trits in plain decimal

> Prior-work discussion, §1D — “It combines two ternary digits”

**Value = 3 × left digit + right digit.** Both digits can be −1, 0 or +1. Read `+−` as “one three minus one unit”, giving 2. Read `−+` as “negative three plus one unit”, giving −2.

| Left digit ↓ / right digit → | −1 | 0 | +1 |
| --- | ---: | ---: | ---: |
| −1 | −4 | −3 | −2 |
| 0 | −1 | 0 | 1 |
| +1 | 2 | 3 | 4 |

This is the unscaled integer behind the ratio of three in [Tied Trit-Planes, introduction](https://arxiv.org/pdf/2608.08910#page=2). A separate group scale can change the actual weight. We will use named digits and a decimal example alongside formulas.

[Back to index](#index)

## Q10

### The three research questions

> Prior-work discussion, §4 — “There are three distinct research problems within this.”

1. **Design.** Choose and document representations. [Jones, §1.3](https://homepage.cs.uiowa.edu/~jones/ternary/numbers.shtml#%23floating:~:text=Floating%20Point%20Numbers) and [Tekum](https://arxiv.org/abs/2512.10964) are prior work. We can propose a new combination without assuming priority.
2. **Investigation.** Measure how much range and detail each component needs. Test the effect of each change and then the combined choices.
3. **Feasibility first.** Adapt the operations of an existing Transformer, initialize its weights from scratch, train it and generate text. Audit every step and verify it learns on unseen text. Hardware speed and quality gains are later questions.

The [dashboard](../README.md#three-research-questions) records these priorities. More available states per digit do not guarantee more useful knowledge per byte. A fair test of that hypothesis must hold resources and evaluation data fixed.

[Back to index](#index)

## Q11

### Lean and mathematical correctness

> Methodology discussion, §1 — “Every experiment should contribute toward answering this question.”

[Lean is recorded as a candidate](methodology.md#before-selecting-a-representation). A good first theorem would prove that every partial sum of at most 4,096 single-trit products fits in nine trits. Then prove encode/decode on a specified domain and a rounding bound with explicit tie rules. For duplicate encodings, decoding an encoded value should preserve the value. Preserving the original digit string requires a canonical representation or a stronger specification. Model quality still requires experiments. No Lean proof has been run.

[Back to index](#index)

## Q12

### Checking the 15 + 5 and 16 + 4 comparison

> FP32 discussion, opening — “I've also performed an initial mathematical comparison using 91 exact numerical inputs across six different numerical representations.”

The label always means **coefficient trits first, exponent trits second**. Our earlier answer used both orders. Here are the checks for the [specific layouts](precision-baseline.md), excluding duplicate encodings. “Normal” here means using a nonzero leading coefficient trit. Smaller magnitudes remain possible at the minimum exponent.

| Property | FP32 | 15 + 5 | 16 + 4 |
| --- | ---: | ---: | ---: |
| Upward gap at 1 | 1.1921 × 10⁻⁷ | 2.0908 × 10⁻⁷ | 6.9692 × 10⁻⁸ |
| Mean distinct positive values per unit of natural log in full normal intervals | 12.102 million | 4.354 million | 13.061 million |
| Approximate worst relative gap in the normal range | 1.1921 × 10⁻⁷ | 4.1815 × 10⁻⁷ | 1.3938 × 10⁻⁷ |
| Smallest positive normal | 1.1755 × 10⁻³⁸ | 9.2747 × 10⁻⁵⁹ | 4.1126 × 10⁻²⁰ |
| Smallest positive including the bottom grid | 1.4013 × 10⁻⁴⁵ | 3.8782 × 10⁻⁶⁵ | 5.7323 × 10⁻²⁷ |

**Density.** FP32 has 2²³ positive normal significands per factor of two. With p coefficient trits, a positive normalized balanced coefficient starts with +1 and has p − 1 free digits, giving 3^(p−1) per factor of three. Divide by ln(2) or ln(3) respectively. Your 7.9% average advantage for 16 + 4 is correct within that domain. It coexists with a roughly 17% larger worst relative gap. A gap is the distance between neighbors. Nearest rounding can err by half that distance. See [Goldberg, Relative Error and Ulps](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html).

**Direction.** At exactly 1 the FP32 upward gap is 2⁻²³ and the downward gap is 2⁻²⁴. For +3.5 × 10⁻⁸, FP32 stays at 1 and 16 + 4 moves. For −3.5 × 10⁻⁸ both move. A single update size cannot describe both directions.

**Rounding.** Dropping a finite tail of balanced trits on a fixed grid discards less than half a step. Exact halfway cases still occur for arbitrary inputs. For example 1/54 is exactly halfway between 0 and 1/27. Also, repeatedly rounding a small positive update to zero creates systematic error. Nearest rounding is not always unbiased.

**Range.** A 16 + 4 number of magnitude 10⁻²⁰ is below the normal range but can still be nonzero. If a gradient has magnitude 10⁻¹⁴, its square is 10⁻²⁸, below half of the smallest 16 + 4 step. It rounds to zero if stored there. [Adam, §2, Algorithm 1](https://arxiv.org/pdf/1412.6980#page=2) averages squared gradients over time. Its second moment is a weighted average, not simply the current square.

**Decision.** Keep both candidates open. The 91 inputs were selected diagnostic cases, not a sample of LLM training values. [Stage 5a](methodology.md#later-experiments) explicitly measures range, lost updates and quality by component. Actual storage and execution cost belong to the later hardware study.

[Back to index](#index)

## Q13

### Why one third terminates

> FP32 discussion, §9 — “It is exactly representable with one fractional trit.”

A finite base-b fraction with k places is an integer divided by b raised to k. A reduced fraction a/d therefore terminates exactly when d divides a power of b. Signed digits change how the numerator is written, but this denominator rule stays the same.

- 1/3 terminates in base 3 because 3 divides 3¹. It also terminates in base 6, where it is 2/6.
- 1/2 terminates in base 2 because 2 divides 2¹. No power of three is even.
- 1/10 terminates in neither base because its denominator contains a factor of five.

[Hayes, Third Base](https://web.williams.edu/Mathematics/sjmiller/public_html/105Sp10/addcomments/Hayes_ThirdBase.htm) considers a different objective. If the cost of a digit is proportional to its number of states, maximize ln(b)/b. The continuous optimum is e, and 3 wins among integer bases in that model. Divisibility explains exactness. The assumed cost function explains radix economy.

[Back to index](#index)
