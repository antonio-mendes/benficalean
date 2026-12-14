import BenficaLean.Audit.Corpus

/-!
# BenficaLean.Audit.Proofs

Machine-checked Lean 4 kernel proofs of every structural cross-reference fact
and defect in the official SL Benfica (Clube + SAD) corpus.
-/

namespace BenficaLean.Audit.Proofs

open BenficaLean.Audit
open BenficaLean.Audit.Corpus

set_option maxRecDepth 2048

/-- Total number of normalized provisions indexed across all 9 Benfica documents. -/
theorem corpus_provision_count : provisionTree.size = 1307 := by decide

/-- Total number of extracted cross-references audited. -/
theorem corpus_reference_count : listLen references = 131 := by decide

/-- Exact count of valid internal & cross-document references verified by the kernel. -/
theorem valid_reference_count :
    countBool (fun r => classifyRef provisionTree r == .valid) references = 115 := by
  decide

/-- Exact count of missing-target structural defects verified by the kernel. -/
theorem missing_target_count :
    countBool (fun r => classifyRef provisionTree r == .missingTarget) references = 7 := by
  decide

/-- Exact count of self-referential article citations verified by the kernel. -/
theorem self_citation_count :
    countBool (fun r => classifyRef provisionTree r == .selfCitation) references = 1 := by
  decide

/-- Every reference classified as `.valid` points to a provision that exists in `provisionTree`. -/
theorem all_valid_refs_resolve :
    allBool (fun r => if classifyRef provisionTree r == .valid then
      match r.targetKey with | some tk => hasProvision provisionTree tk | none => false
      else true) references = true := by
  decide

/-- Every recorded numbering anomaly is genuinely non-monotonic. -/
theorem all_numbering_anomalies_non_monotonic :
    allBool isNonMonotonic numberingAnomalies = true := by
  decide

-- ============================================================================
-- Individual kernel-verified defect theorems
-- ============================================================================

/-- [R-0037] `clube_estatutos_2025:art69:n2` cites `artigo 69.º` (resolving to `clube_estatutos_2025:art69`), classified as `.selfCitation`. -/
theorem defect_R_0037 :
    (findFirst (fun r => r.refId == "R-0037") references).map (classifyRef provisionTree) = some .selfCitation := by
  decide

/-- [R-0039] `clube_estatutos_2025:art69:n3` cites `alínea a) do n.º 3 do artigo 67.º` (resolving to `clube_estatutos_2025:art67:n3:a`), classified as `.missingTarget`. -/
theorem defect_R_0039 :
    (findFirst (fun r => r.refId == "R-0039") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0039_target_absent : hasProvision provisionTree 3201004001 = false := by
  decide

/-- [R-0056] `clube_reg_eleitoral_2025:art5:n4` cites `artigo 47.º, n.º 4` (resolving to `clube_estatutos_2025:art47:n4`), classified as `.missingTarget`. -/
theorem defect_R_0056 :
    (findFirst (fun r => r.refId == "R-0056") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0056_target_absent : hasProvision provisionTree 3141005000 = false := by
  decide

/-- [R-0069] `clube_reg_eleitoral_2021_repub2025:art5:n1` cites `alínea a), do n.º 2, do artigo 55.º` (resolving to `clube_estatutos_2025:art55:n2:a`), classified as `.missingTarget`. -/
theorem defect_R_0069 :
    (findFirst (fun r => r.refId == "R-0069") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0069_target_absent : hasProvision provisionTree 3165003001 = false := by
  decide

/-- [R-0074] `clube_reg_eleitoral_2021_repub2025:art6` cites `artigo 29.º, n.º 1, alíneas c) e d) [c)]` (resolving to `clube_estatutos_2025:art29:n1:c`), classified as `.missingTarget`. -/
theorem defect_R_0074 :
    (findFirst (fun r => r.refId == "R-0074") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0074_target_absent : hasProvision provisionTree 3087002003 = false := by
  decide

/-- [R-0075] `clube_reg_eleitoral_2021_repub2025:art6` cites `artigo 29.º, n.º 1, alíneas c) e d) [d)]` (resolving to `clube_estatutos_2025:art29:n1:d`), classified as `.missingTarget`. -/
theorem defect_R_0075 :
    (findFirst (fun r => r.refId == "R-0075") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0075_target_absent : hasProvision provisionTree 3087002004 = false := by
  decide

/-- [R-0092] `clube_reg_eleitoral_2021_repub2025:art31:c` cites `no número anterior` (resolving to `clube_reg_eleitoral_2021_repub2025:art31:n0`), classified as `.missingTarget`. -/
theorem defect_R_0092 :
    (findFirst (fun r => r.refId == "R-0092") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0092_target_absent : hasProvision provisionTree 9093001000 = false := by
  decide

/-- [R-0094] `clube_reg_eleitoral_2021_repub2025:art35` cites `alínea c) do n.º 1 do artigo 54.º` (resolving to `clube_estatutos_2025:art54:n1:c`), classified as `.missingTarget`. -/
theorem defect_R_0094 :
    (findFirst (fun r => r.refId == "R-0094") references).map (classifyRef provisionTree) = some .missingTarget := by
  decide

theorem defect_R_0094_target_absent : hasProvision provisionTree 3162002003 = false := by
  decide

/-- [N-001] `clube_estatutos_2025:art67` printed `n.º 1` where `n.º 2` was expected. -/
theorem anomaly_N_001 :
    (findFirst (fun a => a.anomalyId == "N-001") numberingAnomalies).map isNonMonotonic = some true := by
  decide

end BenficaLean.Audit.Proofs
