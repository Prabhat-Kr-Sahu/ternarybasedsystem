# E001 — Does a small update survive storage?

[Checklist](../README.md) · [Method](methodology.md)

**Status** — Reference values checked using exact fractions. Implementation follows the [paper review](reading-plan.md), format design and [binary hardware feasibility review](methodology.md#binary-hardware-feasibility). This example remains a fixed-point test case.

## Proposed test

Start with a single weight so we can see exactly where information disappears. Use fixed point for this test because the distance between two neighboring values is constant. The final model may use a different format.

Only change the number of fractional trits used to **store the updated weight**. Keep the input and intermediate arithmetic exact for these examples. For a balanced fraction with $k$ digits and no integer digits, adjacent values are spaced by $3^{-k}$.

- Store three fractional trits in case A and four in case B.
- Round once to the nearest representable value. Break ties toward zero.
- Signal overflow if the exact input is outside the representable range. Never wrap.

## Reference calculation

Take a weight of 1/3, a gradient of 1/9 and a learning rate of 1/9.

$$
w' = w - \eta g = \frac{1}{3} - \frac{1}{9} \times \frac{1}{9} = \frac{26}{81}.
$$

| Case | Spacing | Expected stored value | Change to the weight |
| --- | --- | --- | --- |
| A · Three fractional trits | 1/27 | 9/27 = 1/3 | 0 |
| B · Four fractional trits | 1/81 | 26/81 | −1/81 |

In A the nearest grid point is the original weight. In B the update lands exactly on a grid point. This is a prediction about one update. It establishes no general minimum width for training.

## Acceptance checks for the future implementation

| Input or operation | Required result |
| --- | --- |
| Update above and its sign-reversed counterpart | Match both rows exactly, reversing the output signs for the negative case |
| Zero gradient | Weight unchanged |
| Three-trit inputs ±1/54 | Round to zero at the tie |
| Three-trit addition 1/27 + 1/27 | 2/27, represented by digits (0, +1, −1) after the point |
| Three-trit endpoints ±13/27 | Store exactly |
| Three-trit inputs ±14/27 | Signal overflow |

**Pass condition** — All checks match. Losing the update in case A is an expected result. If case B also loses it, inspect intermediate rounding before increasing precision.

## Decision log

**Pending stage 1c** — Compare these illustrative rules with the selected formats. Keep the original calculation intact and add separate test cases if the agreed rules differ. Attach the observed results here.
