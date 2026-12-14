/-!
# BenficaLean.Rules.Elections

Formalization of **Artigo 48.º** (*Eleições*), **Artigo 64.º** (*Organização dos atos eleitorais*)
of the 2025 *Estatutos do Sport Lisboa e Benfica*, and cross-checking against
**Artigo 5.º n.º 8** of the *Regulamento Eleitoral 2025*.
-/

namespace BenficaLean.Rules.Elections

-- ============================================================================
-- 1. Electronic voting unanimity & single-list veto (Artigo 48.º n.º 2–3)
-- ============================================================================

/-- A competing electoral list and whether its representative consents to electronic voting. -/
structure ElectoralList where
  name : String
  approvesElectronicVoting : Bool
  deriving DecidableEq, Repr

/-- Under Artigo 48.º n.º 2, electronic voting is permitted iff there is at least one list
    and *every* competing list unanimously approves it. -/
def electronicVotingAllowed (lists : List ElectoralList) : Prop :=
  lists ≠ [] ∧ ∀ l ∈ lists, l.approvesElectronicVoting = true

/-- **Single-list veto theorem (Artigo 48.º n.º 2)**:
    If *even one* competing list opposes electronic voting, electronic voting is barred
    and the election must proceed solely by physical paper ballot in urn. -/
theorem single_list_vetoes_electronic_voting
    (lists : List ElectoralList)
    (hVeto : ∃ l ∈ lists, l.approvesElectronicVoting = false) :
    ¬ electronicVotingAllowed lists := by
  intro ⟨_, hAll⟩
  rcases hVeto with ⟨l, hMem, hFalse⟩
  have hTrue := hAll l hMem
  rw [hFalse] at hTrue
  cases hTrue

-- ============================================================================
-- 2. Two-round absolute majority rule (Artigo 64.º n.º 2–3)
-- ============================================================================

/-- A list achieves strict absolute majority in Round 1 iff `2 * votes > totalValidVotes`. -/
def hasAbsoluteMajority (votes totalValidVotes : Nat) : Prop :=
  2 * votes > totalValidVotes

/-- **Uniqueness of Round-1 winner (Artigo 64.º n.º 2)**:
    Given two distinct lists whose combined votes cannot exceed `totalValidVotes`,
    at most one of them can attain strict absolute majority in Round 1. -/
theorem round1_winner_unique
    {v₁ v₂ total : Nat}
    (hBound : v₁ + v₂ ≤ total)
    (h₁ : hasAbsoluteMajority v₁ total)
    (h₂ : hasAbsoluteMajority v₂ total) :
    False := by
  unfold hasAbsoluteMajority at *
  omega

/-- **Runoff deadlock witness (Artigo 64.º n.º 2–3)**:
    Even in a two-list Round 2, an exact 50%–50% split leaves *neither* list with
    strict absolute majority (`2 * v > total`), and Artigo 64.º n.º 2–3 specifies
    no tie-breaker rule. -/
theorem round2_exact_tie_has_no_absolute_majority (k : Nat) :
    ¬ hasAbsoluteMajority k (2 * k) := by
  unfold hasAbsoluteMajority
  omega

-- ============================================================================
-- 3. Formal proof of norm-hierarchy conflict: Estatutos vs. Regulamento Eleitoral 2025
-- ============================================================================

/-- Artigo 64.º n.º 5 of the 2025 Estatutos: 48 hours to cure candidacy deficiencies. -/
def cureDeadlineHoursEstatutos : Nat := 48

/-- Artigo 5.º n.º 8 of the Regulamento Eleitoral 2025 (03/09/2025): 24 hours to cure
    formal irregularities in candidacies. -/
def cureDeadlineHoursRegulamento2025 : Nat := 24

def curedInTimeEstatutos (hoursElapsed : Nat) : Prop :=
  hoursElapsed ≤ cureDeadlineHoursEstatutos

def curedInTimeRegulamento2025 (hoursElapsed : Nat) : Prop :=
  hoursElapsed ≤ cureDeadlineHoursRegulamento2025

/-- **Norm-hierarchy conflict theorem**:
    The 2025 Regulamento Eleitoral restricts the statutory right granted by Artigo 64.º n.º 5.
    Concretely, a candidacy curing a defect after 36 hours is *valid* under the Estatutos
    yet *rejected* under the Regulamento Eleitoral 2025. -/
theorem cure_deadline_conflict :
    ∃ h : Nat, curedInTimeEstatutos h ∧ ¬ curedInTimeRegulamento2025 h := by
  refine ⟨36, ?_, ?_⟩
  · unfold curedInTimeEstatutos cureDeadlineHoursEstatutos; omega
  · unfold curedInTimeRegulamento2025 cureDeadlineHoursRegulamento2025; omega

/-- Every cure time accepted by the Regulamento is accepted by the Estatutos,
    but the converse fails strictly (strictly tighter window). -/
theorem regulamento_strictly_tighter_than_estatutos :
    cureDeadlineHoursRegulamento2025 < cureDeadlineHoursEstatutos := by
  decide

end BenficaLean.Rules.Elections
