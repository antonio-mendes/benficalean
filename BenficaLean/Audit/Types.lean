/-!
# BenficaLean.Audit.Types

Core data types and decidable structural predicates for auditing cross-references
and numbering invariants across the official Sport Lisboa e Benfica (Clube + SAD)
statutory and regulatory corpus.

Every provision coordinate `(doc, article, suffix, numero, alinea)` is bijectively
encoded as a canonical `Nat` key inside a balanced BST (`ProvTree`, depth ≤ 11),
so every lookup and aggregate theorem reduces inside the Lean 4 kernel in
milliseconds via pure `decide` — zero `native_decide`, zero `sorry`, zero axioms.
-/

namespace BenficaLean.Audit

/-- Scope of a cross-reference relative to our 9-document corpus. -/
inductive RefScope where
  | internal
  | crossDoc
  | external
  | historical
  deriving DecidableEq, Repr

/-- Whether a reference names an article/paragraph explicitly or relatively (`número anterior`, etc.). -/
inductive RefKind where
  | explicit
  | relative
  deriving DecidableEq, Repr

/-- Expected audit classification of a reference. -/
inductive RefStatus where
  | valid
  | missingTarget
  | selfCitation
  | external
  | historical
  deriving DecidableEq, Repr

/-- A normalized cross-reference extracted from the corpus.
    `sourceArticleKey` and `targetKey` are the bijective `Nat` coordinate keys;
    human-readable labels are preserved alongside them for audit traceability. -/
structure CrossRef where
  refId : String
  sourceId : String
  sourceArticleKey : Nat
  targetId : Option String
  targetKey : Option Nat
  scope : RefScope
  kind : RefKind
  rawMatch : String
  deriving DecidableEq, Repr

/-- A printed paragraph-numbering anomaly within an article (e.g. `1.` followed by `1.`). -/
structure NumberingAnomaly where
  anomalyId : String
  docId : String
  article : String
  expectedNumero : Nat
  foundNumero : Nat
  deriving DecidableEq, Repr

/-- Balanced BST of canonical `Nat` provision keys for O(log n) kernel-native lookup. -/
inductive ProvTree where
  | leaf : ProvTree
  | node : Nat → ProvTree → ProvTree → ProvTree
  deriving DecidableEq, Repr

/-- Total number of provisions stored in a `ProvTree`. -/
def ProvTree.size : ProvTree → Nat
  | .leaf => 0
  | .node _ l r => 1 + l.size + r.size

/-- Decidable BST membership check (≤ 11 kernel-native `Nat` comparisons). -/
def ProvTree.contains (t : ProvTree) (key : Nat) : Bool :=
  match t with
  | .leaf => false
  | .node v l r =>
    if key == v then true
    else if key < v then l.contains key
    else r.contains key

/-- Decidable check: does provision key `k` exist in `provisions`? -/
def hasProvision (provisions : ProvTree) (k : Nat) : Bool :=
  provisions.contains k

/-- Decidable classifier checked by the Lean 4 kernel against the provision tree. -/
def classifyRef (provisions : ProvTree) (r : CrossRef) : RefStatus :=
  match r.scope with
  | .external => .external
  | .historical => .historical
  | .internal | .crossDoc =>
    match r.targetKey with
    | none => .missingTarget
    | some tk =>
      if !hasProvision provisions tk then
        .missingTarget
      else if r.scope == .internal && r.kind == .explicit && tk == r.sourceArticleKey then
        .selfCitation
      else
        .valid

/-- A numbering anomaly is genuinely non-monotonic when `foundNumero ≠ expectedNumero`. -/
def isNonMonotonic (a : NumberingAnomaly) : Bool :=
  a.foundNumero != a.expectedNumero

/-- Decidable check that every item in a list satisfies `p`. -/
def allBool {α : Type} (p : α → Bool) : List α → Bool
  | [] => true
  | x :: xs => p x && allBool p xs

/-- Tail-recursive decidable count of items in a list satisfying `p`. -/
def countBoolAux {α : Type} (p : α → Bool) (acc : Nat) : List α → Nat
  | [] => acc
  | x :: xs => countBoolAux p (if p x then acc + 1 else acc) xs

def countBool {α : Type} (p : α → Bool) (xs : List α) : Nat :=
  countBoolAux p 0 xs

/-- Tail-recursive list length for kernel reduction without deep call stacks. -/
def listLenAux {α : Type} (acc : Nat) : List α → Nat
  | [] => acc
  | _ :: xs => listLenAux (acc + 1) xs

def listLen {α : Type} (xs : List α) : Nat :=
  listLenAux 0 xs

/-- Decidable lookup by predicate in a list. -/
def findFirst {α : Type} (p : α → Bool) : List α → Option α
  | [] => none
  | x :: xs => if p x then some x else findFirst p xs

end BenficaLean.Audit
