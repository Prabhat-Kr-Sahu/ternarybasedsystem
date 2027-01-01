import TritPlanes

/- E003. Bounds on mathematical integers for the E002 row and reduction stages.
   Each partial sum is a dot product over its own n terms, in any order.
   The instruction mapping and the absence of duplicated terms are external
   obligations of a concrete kernel. -/
namespace TritPlanes

theorem total_bound {n limit : Nat} (f : Fin n → Int)
    (hf : ∀ i, (f i).natAbs ≤ limit) :
    (total n f).natAbs ≤ n * limit := by
  induction n with
  | zero => simp [total]
  | succ n ih =>
    rw [total, Nat.succ_mul]
    exact Nat.le_trans (Int.natAbs_add_le _ _)
      (Nat.add_le_add (ih (fun i => f i.castSucc) (fun i => hf i.castSucc))
        (hf (Fin.last n)))

theorem dot_bound {n K A B : Nat} (hn : n ≤ K) (w x : Fin n → Int)
    (hw : ∀ i, (w i).natAbs ≤ A) (hx : ∀ i, (x i).natAbs ≤ B) :
    (total n (fun i => w i * x i)).natAbs ≤ K * (A * B) := by
  apply Nat.le_trans _ (Nat.mul_le_mul_right (A * B) hn)
  apply total_bound
  intro i
  rw [Int.natAbs_mul]
  exact Nat.mul_le_mul (hw i) (hx i)

theorem constant_sum (n : Nat) (z : Int) :
    total n (fun _ => z) = (n : Int) * z := by
  induction n with
  | zero => simp [total]
  | succ n ih =>
    rw [total, ih, Int.ofNat_succ, Int.add_mul, Int.one_mul]

-- A symmetric magnitude bound also fits two's complement. The extra negative
-- code cannot lower the required width because the positive extreme is legal.
def Covers (limit : Nat) : Prop :=
  ∀ (n : Nat), n ≤ 4096 → ∀ (w x : Fin n → Int),
    (∀ i, (w i).natAbs ≤ 4) → (∀ i, (x i).natAbs ≤ 40) →
    (total n (fun i => w i * x i)).natAbs ≤ limit

theorem covers_iff (limit : Nat) : Covers limit ↔ 655360 ≤ limit := by
  constructor
  · intro h
    have witness := h 4096 (Nat.le_refl _) (fun _ => 4) (fun _ => 40)
      (fun _ => Nat.le_refl 4) (fun _ => Nat.le_refl 40)
    rw [constant_sum] at witness
    exact witness
  · intro h n hn w x hw hx
    exact Nat.le_trans (dot_bound hn w x hw hx) h

def binaryMax (b : Nat) := 2^(b-1) - 1
def ternaryMax (t : Nat) := (3^t - 1) / 2

theorem binary_min (b : Nat) : Covers (binaryMax b) ↔ 21 ≤ b := by
  rw [covers_iff, binaryMax]
  constructor
  · intro h
    by_cases hb : 21 ≤ b
    · exact hb
    · have p : 2^(b-1) ≤ 524288 :=
        Nat.pow_le_pow_right (n := 2) (j := 19) (by decide) (by omega)
      omega
  · intro hb
    have p : 1048576 ≤ 2^(b-1) :=
      Nat.pow_le_pow_right (n := 2) (i := 20) (by decide) (by omega)
    omega

theorem ternary_min (t : Nat) : Covers (ternaryMax t) ↔ 13 ≤ t := by
  rw [covers_iff, ternaryMax]
  constructor
  · intro h
    by_cases ht : 13 ≤ t
    · exact ht
    · have p : 3^t ≤ 531441 :=
        Nat.pow_le_pow_right (n := 3) (j := 12) (by decide) (by omega)
      omega
  · intro ht
    have p : 1594323 ≤ 3^t :=
      Nat.pow_le_pow_right (n := 3) (i := 13) (by decide) ht
    omega

-- Each AVX2 lane sees two terms per 32-byte chunk in a separate plane,
-- or four terms per chunk in the combined path after pairwise widening.
theorem split_lane {n : Nat} (hn : n ≤ 256) (t x : Fin n → Int)
    (ht : ∀ i, (t i).natAbs ≤ 1) (hx : ∀ i, (x i).natAbs ≤ 40) :
    (total n (fun i => t i * x i)).natAbs ≤ 10240 :=
  dot_bound hn t x ht hx

theorem folded_lane {n : Nat} (hn : n ≤ 512) (w x : Fin n → Int)
    (hw : ∀ i, (w i).natAbs ≤ 4) (hx : ∀ i, (x i).natAbs ≤ 40) :
    (total n (fun i => w i * x i)).natAbs ≤ 81920 :=
  dot_bound hn w x hw hx

theorem pair_bound {n : Nat} (hn : n ≤ 2) (w x : Fin n → Int)
    (hw : ∀ i, (w i).natAbs ≤ 4) (hx : ∀ i, (x i).natAbs ≤ 40) :
    (total n (fun i => w i * x i)).natAbs ≤ 320 :=
  dot_bound hn w x hw hx

theorem plane_bound {n : Nat} (hn : n ≤ 4096) (t x : Fin n → Int)
    (ht : ∀ i, (t i).natAbs ≤ 1) (hx : ∀ i, (x i).natAbs ≤ 40) :
    (total n (fun i => t i * x i)).natAbs ≤ 163840 :=
  dot_bound hn t x ht hx

theorem recombine_bound (h l : Int) (hh : h.natAbs ≤ 163840) (hl : l.natAbs ≤ 163840) :
    (3 * h).natAbs ≤ 491520 ∧ (3 * h + l).natAbs ≤ 655360 := by
  omega

theorem stage_widths :
    40 ≤ binaryMax 8 ∧ 320 ≤ binaryMax 16 ∧ 10240 ≤ binaryMax 16 ∧
    81920 ≤ binaryMax 32 ∧ 655360 ≤ binaryMax 32 := by decide

end TritPlanes
