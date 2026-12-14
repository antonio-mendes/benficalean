/-!
# BenficaLean.Rules.Voting

Formalization of **Artigo 25.º** (*Direito de voto dos sócios*) and
**Artigo 61.º n.º 3 / Artigo 64.º n.º 7** (10,000-vote thresholds)
of the 2025 *Estatutos do Sport Lisboa e Benfica*.
-/

namespace BenficaLean.Rules.Voting

/-- Membership category relevant to Artigo 25.º n.º 1. -/
inductive MemberCategory where
  | efetivo
  | correspondente
  | honorarioOrOther
  deriving DecidableEq, Repr

/-- State of a Club member (`sócio`) for voting-weight evaluation. -/
structure Socio where
  category : MemberCategory
  /-- Full completed years of affiliation (`> 1` means strictly more than 1 year).
      For exact calendar-day resolution we also model `daysAffiliated` below. -/
  daysAffiliated : Nat
  isAdult : Bool
  inFullRights : Bool
  quotasUpToDate : Bool
  deriving DecidableEq, Repr

/-- Standard non-leap year threshold in days used to express exact seniority boundaries. -/
def yearDays : Nat := 365

/-- Eligibility to vote (Artigo 25.º n.º 1 + Regulamento Eleitoral 2025 Artigo 2.º):
    efetivo or correspondente, adult, in full rights, quotas paid, strictly > 1 year. -/
def canVote (s : Socio) : Bool :=
  (s.category == .efetivo || s.category == .correspondente) &&
  s.isAdult &&
  s.inFullRights &&
  s.quotasUpToDate &&
  (s.daysAffiliated > yearDays)

/-- Artigo 25.º n.º 1 voting-power tiers (in votes) by exact days of affiliation:
    - `> 1 yr` and `≤ 5 yrs`  → 3 votes
    - `> 5 yrs` and `≤ 10 yrs` → 10 votes
    - `> 10 yrs` and `≤ 25 yrs` → 20 votes
    - `> 25 yrs` → 50 votes -/
def seniorityVotes (days : Nat) : Nat :=
  if days ≤ yearDays then 0
  else if days ≤ 5 * yearDays then 3
  else if days ≤ 10 * yearDays then 10
  else if days ≤ 25 * yearDays then 20
  else 50

/-- Effective voting weight of a sócio under Artigo 25.º. -/
def votingPower (s : Socio) : Nat :=
  if canVote s then seniorityVotes s.daysAffiliated else 0

-- ============================================================================
-- Bracket predicates mirroring the four literal alíneas of Artigo 25.º n.º 1
-- ============================================================================

def inBracketA (days : Nat) : Prop := yearDays < days ∧ days ≤ 5 * yearDays
def inBracketB (days : Nat) : Prop := 5 * yearDays < days ∧ days ≤ 10 * yearDays
def inBracketC (days : Nat) : Prop := 10 * yearDays < days ∧ days ≤ 25 * yearDays
def inBracketD (days : Nat) : Prop := 25 * yearDays < days

/-- **Completeness**: every seniority strictly above 1 year falls into at least one bracket. -/
theorem brackets_complete (days : Nat) (h : yearDays < days) :
    inBracketA days ∨ inBracketB days ∨ inBracketC days ∨ inBracketD days := by
  unfold inBracketA inBracketB inBracketC inBracketD yearDays at *
  omega

/-- **Disjointness**: no seniority can fall into two different brackets simultaneously
    (no boundary overlap at 5, 10, or 25 years). -/
theorem brackets_disjoint_AB (d : Nat) : ¬ (inBracketA d ∧ inBracketB d) := by
  unfold inBracketA inBracketB yearDays; omega

theorem brackets_disjoint_BC (d : Nat) : ¬ (inBracketB d ∧ inBracketC d) := by
  unfold inBracketB inBracketC yearDays; omega

theorem brackets_disjoint_CD (d : Nat) : ¬ (inBracketC d ∧ inBracketD d) := by
  unfold inBracketC inBracketD yearDays; omega

/-- **Strict 1-year boundary**: a sócio with *exactly* 1 year (`365` days) has 0 votes
    because Artigo 25.º n.º 1 requires *"mais de um ano"* (strict inequality). -/
theorem exact_one_year_has_zero_votes : seniorityVotes yearDays = 0 := by
  decide

/-- **Monotonicity**: greater seniority never reduces a sócio's voting power. -/
theorem seniorityVotes_monotone {d₁ d₂ : Nat} (h : d₁ ≤ d₂) :
    seniorityVotes d₁ ≤ seniorityVotes d₂ := by
  unfold seniorityVotes yearDays
  by_cases a1 : d₁ ≤ 365
  · simp only [a1, ↓reduceIte]; omega
  · have b1 : ¬ d₂ ≤ 365 := by omega
    simp only [a1, b1, ↓reduceIte]
    by_cases a2 : d₁ ≤ 5 * 365
    · simp only [a2, ↓reduceIte]
      by_cases b2 : d₂ ≤ 5 * 365
      · simp only [b2, ↓reduceIte]; omega
      · simp only [b2, ↓reduceIte]
        by_cases b3 : d₂ ≤ 10 * 365
        · simp only [b3, ↓reduceIte]; omega
        · simp only [b3, ↓reduceIte]
          by_cases b4 : d₂ ≤ 25 * 365
          · simp only [b4, ↓reduceIte]; omega
          · simp only [b4, ↓reduceIte]; omega
    · have b2 : ¬ d₂ ≤ 5 * 365 := by omega
      simp only [a2, b2, ↓reduceIte]
      by_cases a3 : d₁ ≤ 10 * 365
      · simp only [a3, ↓reduceIte]
        by_cases b3 : d₂ ≤ 10 * 365
        · simp only [b3, ↓reduceIte]; omega
        · simp only [b3, ↓reduceIte]
          by_cases b4 : d₂ ≤ 25 * 365
          · simp only [b4, ↓reduceIte]; omega
          · simp only [b4, ↓reduceIte]; omega
      · have b3 : ¬ d₂ ≤ 10 * 365 := by omega
        simp only [a3, b3, ↓reduceIte]
        by_cases a4 : d₁ ≤ 25 * 365
        · simp only [a4, ↓reduceIte]
          by_cases b4 : d₂ ≤ 25 * 365
          · simp only [b4, ↓reduceIte]; omega
          · simp only [b4, ↓reduceIte]; omega
        · have b4 : ¬ d₂ ≤ 25 * 365 := by omega
          simp only [a4, b4, ↓reduceIte]; omega

/-- **Upper bound**: no individual sócio holds more than 50 votes. -/
theorem votingPower_le_50 (s : Socio) : votingPower s ≤ 50 := by
  unfold votingPower seniorityVotes yearDays
  split
  · repeat (split <;> try omega)
  · omega

/-- **Minimum eligible positive weight**: any eligible voter has at least 3 votes
    (raised from 1 vote to 3 votes in the 2025 statutory revision). -/
theorem eligible_has_at_least_3_votes (s : Socio) (h : canVote s = true) :
    3 ≤ votingPower s := by
  unfold votingPower
  rw [h]
  simp only [ite_true]
  unfold canVote at h
  simp only [Bool.and_eq_true, decide_eq_true_eq] at h
  have hdays : yearDays < s.daysAffiliated := h.2
  unfold seniorityVotes yearDays at *
  split
  · omega
  · split
    · omega
    · split
      · omega
      · split <;> omega

/-- **10,000-vote threshold (Art. 61.º n.º 3 & Art. 64.º n.º 7)**:
    At least **200** sócios are mathematically required to reach 10,000 votes
    (achievable with 200 senior 50-vote sócios; 199 can never suffice). -/
theorem min_socios_for_10000_votes (n : Nat) (h : n < 200) :
    n * 50 < 10000 := by
  omega

/-- With only junior 3-vote sócios (1–5 years), **3,334** sócios are needed to reach 10,000 votes
    (3,333 only yields 9,999). -/
theorem junior_socios_for_10000_votes :
    3333 * 3 < 10000 ∧ 10000 ≤ 3334 * 3 := by
  omega

end BenficaLean.Rules.Voting
