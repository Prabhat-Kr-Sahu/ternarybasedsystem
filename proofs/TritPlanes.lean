import Init

/- Exact arithmetic only. Each output row has its own two planes, and the
   input vector can be any column of a matrix. No finite-width assumptions. -/
namespace TritPlanes

inductive Trit where
  | neg | zero | pos

def digit : Trit → Int
  | .neg => -1
  | .zero => 0
  | .pos => 1

def contribution (t : Trit) (x : Int) : Int :=
  match t with
  | .neg => -x
  | .zero => 0
  | .pos => x

theorem digit_mul (t : Trit) (x : Int) :
    digit t * x = contribution t x := by
  cases t <;> simp [digit, contribution, Int.neg_mul]

def total : (n : Nat) → (Fin n → Int) → Int
  | 0, _ => 0
  | n+1, f => total n (fun i => f i.castSucc) + f (Fin.last n)

theorem combine (n : Nat) (a b : Fin n → Int) :
    total n (fun i => 3 * a i + b i) = 3 * total n a + total n b := by
  induction n with
  | zero => simp [total]
  | succ n ih =>
    simp only [total]
    rw [ih (fun i => a i.castSucc) (fun i => b i.castSucc), Int.mul_add]
    omega

def direct {n : Nat} (h l : Fin n → Trit) (x : Fin n → Int) : Int :=
  total n (fun i => (3 * digit (h i) + digit (l i)) * x i)

def plane {n : Nat} (t : Fin n → Trit) (x : Fin n → Int) : Int :=
  total n (fun i => contribution (t i) (x i))

theorem splitDot {n : Nat} (h l : Fin n → Trit) (x : Fin n → Int) :
    direct h l x = 3 * plane h x + plane l x := by
  simp only [direct, plane, Int.add_mul, Int.mul_assoc, digit_mul]
  exact combine n (fun i => contribution (h i) (x i)) (fun i => contribution (l i) (x i))

theorem split4096 (h l : Fin 4096 → Trit) (x : Fin 4096 → Int) :
    direct h l x = 3 * plane h x + plane l x :=
  splitDot h l x

end TritPlanes
