/-!
# BenficaLean.Rules.Governance

Formalization of key governance, term-limit, remuneration, SAD-control, and
statutory-revision rules of the 2025 *Estatutos do Sport Lisboa e Benfica*:
- **Artigo 6.º n.º 2** (Club majority control of Benfica SAD)
- **Artigo 50.º n.º 1 alínea b)** (3-consecutive-term President limit & cross-organ rotation analysis)
- **Artigo 59.º n.º 2, 67.º, 73.º n.º 2** (Presidential eligibility: 15 uninterrupted years & age 35)
- **Artigo 68.º n.º 4–5** (0.5% consolidated turnover remuneration cap & SAD non-accumulation)
- **Artigo 88.º–89.º** (Statutory revision cooldown, extraordinary quorum, notice, 3/4 supermajority)
-/

namespace BenficaLean.Rules.Governance

-- ============================================================================
-- 1. Term limits & cross-organ rotation (Artigo 50.º n.º 1 alínea b))
-- ============================================================================

/-- The four organs whose Presidencies are covered by Artigo 50.º n.º 1 b). -/
inductive Organ where
  | mesaAssembleiaGeral
  | direcao
  | conselhoFiscal
  | comissaoRemuneracoes
  deriving DecidableEq, Repr

/-- Role held in an organ during a mandate. -/
inductive Role where
  | presidente
  | otherMember
  deriving DecidableEq, Repr

/-- A single mandate record for a member. -/
structure MandateRecord where
  organ : Organ
  role : Role
  deriving DecidableEq, Repr

/-- Whether a member served as President of `targetOrgan` during the last 3 consecutive mandates
    (represented as `[m_{t-1}, m_{t-2}, m_{t-3}]`). -/
def servedThreeConsecutiveTermsAsPresident (history : List (Option MandateRecord)) (o : Organ) : Prop :=
  match history with
  | some r₁ :: some r₂ :: some r₃ :: _ =>
      r₁.organ = o ∧ r₁.role = .presidente ∧
      r₂.organ = o ∧ r₂.role = .presidente ∧
      r₃.organ = o ∧ r₃.role = .presidente
  | _ => False

/-- Artigo 50.º n.º 1 b): *"sendo que o impedimento apenas abrange candidaturas ao órgão
    em que exerceram o mandato."* -/
def barredByTermLimit (history : List (Option MandateRecord)) (candidateOrgan : Organ) : Prop :=
  servedThreeConsecutiveTermsAsPresident history candidateOrgan

/-- **Same-organ 4th-term prohibition**:
    A President of the Direção for 3 consecutive mandates is barred from running for
    *any* role in the Direção in the 4th mandate. -/
theorem three_term_direcao_president_barred_from_direcao :
    let h : List (Option MandateRecord) :=
      [ some ⟨.direcao, .presidente⟩,
        some ⟨.direcao, .presidente⟩,
        some ⟨.direcao, .presidente⟩ ]
    barredByTermLimit h .direcao := by
  simp [barredByTermLimit, servedThreeConsecutiveTermsAsPresident]

/-- **Cross-organ rotation witness (Artigo 50.º n.º 1 b) structural loophole)**:
    Because the bar *"apenas abrange candidaturas ao órgão em que exerceram o mandato"*,
    a 3-term President of the Direção is **NOT** barred by Artigo 50.º n.º 1 b) from
    immediately running for Presidente da Mesa da Assembleia Geral (or Conselho Fiscal /
    Comissão de Remunerações) in mandate 4. -/
theorem three_term_direcao_president_may_run_for_mag :
    let h : List (Option MandateRecord) :=
      [ some ⟨.direcao, .presidente⟩,
        some ⟨.direcao, .presidente⟩,
        some ⟨.direcao, .presidente⟩ ]
    ¬ barredByTermLimit h .mesaAssembleiaGeral := by
  simp [barredByTermLimit, servedThreeConsecutiveTermsAsPresident]

/-- **Vice-President non-coverage witness**:
    A Vice-President of the Direção for 3 consecutive terms is not barred from running
    for the Direção in mandate 4 (the limit applies only to *Presidentes*). -/
theorem three_term_vp_not_barred :
    let h : List (Option MandateRecord) :=
      [ some ⟨.direcao, .otherMember⟩,
        some ⟨.direcao, .otherMember⟩,
        some ⟨.direcao, .otherMember⟩ ]
    ¬ barredByTermLimit h .direcao := by
  simp [barredByTermLimit, servedThreeConsecutiveTermsAsPresident]

-- ============================================================================
-- 2. Presidential eligibility (Art. 59.º n.º 2, Art. 67.º, Art. 73.º n.º 2)
-- ============================================================================

/-- Minimum requirements to run for President of MAG, Direção, or Conselho Fiscal:
    15 uninterrupted years as sócio efetivo and 35 years of age on election day. -/
def eligibleForPresidency (isEfetivo : Bool) (uninterruptedYears ageYears : Nat) : Prop :=
  isEfetivo = true ∧ uninterruptedYears ≥ 15 ∧ ageYears ≥ 35

theorem presidency_requires_both_age_and_seniority
    {ef : Bool} {yrs age : Nat}
    (h : eligibleForPresidency ef yrs age) :
    yrs ≥ 15 ∧ age ≥ 35 :=
  ⟨h.2.1, h.2.2⟩

-- ============================================================================
-- 3. Direção remuneration cap & SAD non-accumulation (Artigo 68.º n.º 4–5)
-- ============================================================================

/-- Artigo 68.º n.º 4: total fixed + variable remuneration of all Direção members
    cannot exceed 0.5% (`1 / 200`) of consolidated turnover of participadas in the prior year. -/
def withinRemunerationCap (totalFixed totalVariable consolidatedTurnover : Nat) : Prop :=
  200 * (totalFixed + totalVariable) ≤ consolidatedTurnover

/-- Artigo 68.º n.º 5: remuneration as Clube Direção member cannot be accumulated with
    remuneration as a board/management member of a participada (e.g., Benfica SAD). -/
def respectsNonAccumulation (clubePay sadBoardPay : Nat) : Prop :=
  clubePay = 0 ∨ sadBoardPay = 0

/-- If a Direção member receives positive Clube pay, their SAD board pay must be 0. -/
theorem clube_pay_forbids_sad_board_pay
    {clubePay sadPay : Nat}
    (hRule : respectsNonAccumulation clubePay sadPay)
    (hPos : clubePay > 0) :
    sadPay = 0 := by
  rcases hRule with hZero | hSadZero
  · omega
  · exact hSadZero

/-- Example check: on €250M consolidated turnover, the maximum legal total Direção
    remuneration pool is exactly €1.25M (`1_250_000`); €1.25M + 1 violates Artigo 68.º n.º 4. -/
theorem remuneration_cap_at_250M :
    withinRemunerationCap 1000000 250000 250000000 ∧
    ¬ withinRemunerationCap 1000000 250001 250000000 := by
  unfold withinRemunerationCap
  omega

-- ============================================================================
-- 4. Club majority control of Benfica SAD (Artigo 6.º n.º 2 & Artigo 90.º f))
-- ============================================================================

/-- Artigo 6.º n.º 2: SL Benfica must always hold strict majority (> 50%) of share capital
    and corresponding voting rights in its sports companies (SAD). -/
def clubeHoldsSADMajority (clubeShares totalShares : Nat) : Prop :=
  2 * clubeShares > totalShares

/-- No rival shareholder (or coalition holding the remaining shares) can ever outvote the Club
    while Artigo 6.º n.º 2 holds. -/
theorem sad_control_prevents_rival_majority
    {clubeShares rivalShares totalShares : Nat}
    (hSum : clubeShares + rivalShares ≤ totalShares)
    (hCtrl : clubeHoldsSADMajority clubeShares totalShares) :
    rivalShares < clubeShares := by
  unfold clubeHoldsSADMajority at hCtrl
  omega

-- ============================================================================
-- 5. Statutory revision rules (Artigo 88.º & Artigo 89.º)
-- ============================================================================

/-- Procedural preconditions for convening a statutory revision AG (Artigo 88.º–89.º). -/
structure RevisionSession where
  yearsSinceLastRevision : Nat
  isLegalNecessity : Bool
  noticeDays : Nat
  textPublishedDaysBefore : Nat
  presentVotingMembers : Nat
  totalVotingMembers : Nat
  votesFor : Nat
  totalValidVotes : Nat

/-- Timing & extraordinary-quorum condition (Artigo 88.º n.º 1–2):
    either ≥ 8 years elapsed, or legal necessity, or extraordinary attendance ≥ 50% of all voting sócios. -/
def validRevisionTiming (r : RevisionSession) : Prop :=
  r.yearsSinceLastRevision ≥ 8 ∨
  r.isLegalNecessity = true ∨
  2 * r.presentVotingMembers ≥ r.totalVotingMembers

/-- Artigo 89.º n.º 2–3: 60 days notice, 15 days text disclosure, and 3/4 supermajority. -/
def validRevisionApproval (r : RevisionSession) : Prop :=
  validRevisionTiming r ∧
  r.noticeDays ≥ 60 ∧
  r.textPublishedDaysBefore ≥ 15 ∧
  r.totalValidVotes > 0 ∧
  4 * r.votesFor ≥ 3 * r.totalValidVotes

/-- **March 8, 2025 revision check**: 91% approval (e.g., 910 of 1000) easily satisfies
    the 3/4 (75%) threshold of Artigo 89.º n.º 3. -/
theorem supermajority_91_percent_passes : 4 * 91 ≥ 3 * 100 := by omega

/-- **Blocking minority**: strictly more than 25% votes against (or abstaining/against out of valid votes)
    blocks any statutory revision. -/
theorem quarter_plus_one_blocks_revision
    {votesFor votesAgainst total : Nat}
    (hSum : votesFor + votesAgainst = total)
    (hBlock : 4 * votesAgainst > total) :
    ¬ (4 * votesFor ≥ 3 * total) := by
  omega

end BenficaLean.Rules.Governance
