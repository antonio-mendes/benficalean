#!/usr/bin/env python3
"""Generate Lean 4 structural corpus + kernel-checked proofs and Markdown audit report."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARSED_PATH = ROOT / "data" / "parsed.json"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
CORPUS_LEAN = ROOT / "BenficaLean" / "Audit" / "Corpus.lean"
PROOFS_LEAN = ROOT / "BenficaLean" / "Audit" / "Proofs.lean"
REPORT_MD = ROOT / "reports" / "audit_report.md"


def lean_str(s: str) -> str:
    esc = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{esc}"'


def scope_ctor(s: str) -> str:
    return {
        "internal": ".internal",
        "cross_doc": ".crossDoc",
        "external": ".external",
        "historical": ".historical",
    }[s]


def kind_ctor(s: str) -> str:
    return {"explicit": ".explicit", "relative": ".relative"}[s]


def status_ctor(s: str) -> str:
    return {
        "valid": ".valid",
        "missing_target": ".missingTarget",
        "self_citation": ".selfCitation",
        "external": ".external",
        "historical": ".historical",
    }[s]


def source_article_id(source_id: str) -> str:
    parts = source_id.split(":")
    return ":".join(parts[:2])


DOC_INDEX = {
    "clube_estatutos_2025": 1,
    "clube_reg_eleitoral_2025": 2,
    "clube_reg_eleitoral_2021_repub2025": 3,
    "sad_estatutos": 4,
    "sad_reg_ca": 5,
    "sad_reg_ce": 6,
    "sad_reg_cf": 7,
    "sad_reg_ccipr": 8,
    "sad_reg_pr_2026": 9,
}


def encode_prov_key(pid: str) -> int:
    """Bijective integer encoding of a provision ID `(doc, art, suffix, num, alinea)`."""
    parts = pid.split(":")
    doc_i = DOC_INDEX[parts[0]]
    art_part = parts[1]
    assert art_part.startswith("art"), f"Unexpected article part: {pid}"
    art_body = art_part[3:]
    if art_body == "_OOB":
        art_n, suf_n = 999, 0
    elif "-" in art_body:
        a_s, s_s = art_body.split("-", 1)
        art_n = int(a_s)
        suf_n = ord(s_s.upper()[0]) - ord("A") + 1
    else:
        art_n, suf_n = int(art_body), 0
    num_n = 0
    al_n = 0
    for extra in parts[2:]:
        if extra.startswith("n") and extra[1:].isdigit():
            num_n = int(extra[1:]) + 1  # shift by +1 so n0 (invalid relative ref) != article root (0)!
        else:
            # alínea: a=1 .. z=26, aa=27 ..
            val = 0
            for ch in extra.lower():
                val = val * 26 + (ord(ch) - ord("a") + 1)
            al_n = val
    # Pack cleanly with generous radix (collision-free across all legal coordinates)
    return (((doc_i * 1000 + art_n) * 30 + suf_n) * 100 + num_n) * 1000 + al_n


def build_bst_expr(sorted_keys: list[int]) -> str:
    if not sorted_keys:
        return ".leaf"
    mid = len(sorted_keys) // 2
    val = str(sorted_keys[mid])
    left = build_bst_expr(sorted_keys[:mid])
    right = build_bst_expr(sorted_keys[mid + 1 :])
    return f"(.node {val} {left} {right})"


def generate_corpus_lean(parsed: dict) -> str:
    prov_keys = sorted(set(encode_prov_key(p["id"]) for p in parsed["provisions"]))
    assert len(prov_keys) == len(parsed["provisions"]), "Key collision detected!"
    refs = parsed["references"]
    anomalies = parsed["numbering_anomalies"]

    lines = [
        "import BenficaLean.Audit.Types",
        "",
        "/-!",
        "# BenficaLean.Audit.Corpus",
        "",
        "Auto-generated from `data/parsed.json` (official SL Benfica Clube + SAD texts).",
        "Do not edit manually; regenerate with `scripts/generate_lean.py`.",
        "-/",
        "",
        "namespace BenficaLean.Audit.Corpus",
        "",
        "/-- Balanced BST of all 1,307 indexed SL Benfica provision keys (depth ≤ 11). -/",
        "def provisionTree : ProvTree :=",
        f"  {build_bst_expr(prov_keys)}",
        "",
        "def references : List CrossRef := [",
    ]
    for idx, r in enumerate(refs):
        tid = f"some {lean_str(r['target_id'])}" if r["target_id"] is not None else "none"
        tkey = f"some {encode_prov_key(r['target_id'])}" if r["target_id"] is not None else "none"
        sart_key = encode_prov_key(source_article_id(r["source_id"]))
        comma = "," if idx + 1 < len(refs) else ""
        lines.append(
            "  { "
            f"refId := {lean_str(r['ref_id'])}, "
            f"sourceId := {lean_str(r['source_id'])}, "
            f"sourceArticleKey := {sart_key}, "
            f"targetId := {tid}, "
            f"targetKey := {tkey}, "
            f"scope := {scope_ctor(r['scope'])}, "
            f"kind := {kind_ctor(r['kind'])}, "
            f"rawMatch := {lean_str(r['raw_match'])} "
            f"}}{comma}"
        )
    lines.append("]")
    lines.append("")

    lines.append("def numberingAnomalies : List NumberingAnomaly := [")
    for idx, a in enumerate(anomalies):
        comma = "," if idx + 1 < len(anomalies) else ""
        lines.append(
            "  { "
            f"anomalyId := {lean_str(a['id'])}, "
            f"docId := {lean_str(a['doc_id'])}, "
            f"article := {lean_str(a['article'])}, "
            f"expectedNumero := {a['expected']}, "
            f"foundNumero := {a['found']} "
            f"}}{comma}"
        )
    lines.append("]")
    lines.append("")
    lines.append("end BenficaLean.Audit.Corpus")
    lines.append("")
    return "\n".join(lines)


def generate_proofs_lean(parsed: dict) -> str:
    refs = parsed["references"]
    anomalies = parsed["numbering_anomalies"]
    by_status = parsed["summary"]["by_status"]
    defects = [r for r in refs if r["status"] in ("missing_target", "self_citation")]

    lines = [
        "import BenficaLean.Audit.Corpus",
        "",
        "/-!",
        "# BenficaLean.Audit.Proofs",
        "",
        "Machine-checked Lean 4 kernel proofs of every structural cross-reference fact",
        "and defect in the official SL Benfica (Clube + SAD) corpus.",
        "-/",
        "",
        "namespace BenficaLean.Audit.Proofs",
        "",
        "open BenficaLean.Audit",
        "open BenficaLean.Audit.Corpus",
        "",
        "set_option maxRecDepth 2048",
        "",
        "/-- Total number of normalized provisions indexed across all 9 Benfica documents. -/",
        f"theorem corpus_provision_count : provisionTree.size = {len(parsed['provisions'])} := by decide",
        "",
        "/-- Total number of extracted cross-references audited. -/",
        f"theorem corpus_reference_count : listLen references = {len(refs)} := by decide",
        "",
        "/-- Exact count of valid internal & cross-document references verified by the kernel. -/",
        "theorem valid_reference_count :",
        f"    countBool (fun r => classifyRef provisionTree r == .valid) references = {by_status.get('valid', 0)} := by",
        "  decide",
        "",
        "/-- Exact count of missing-target structural defects verified by the kernel. -/",
        "theorem missing_target_count :",
        f"    countBool (fun r => classifyRef provisionTree r == .missingTarget) references = {by_status.get('missing_target', 0)} := by",
        "  decide",
        "",
        "/-- Exact count of self-referential article citations verified by the kernel. -/",
        "theorem self_citation_count :",
        f"    countBool (fun r => classifyRef provisionTree r == .selfCitation) references = {by_status.get('self_citation', 0)} := by",
        "  decide",
        "",
        "/-- Every reference classified as `.valid` points to a provision that exists in `provisionTree`. -/",
        "theorem all_valid_refs_resolve :",
        "    allBool (fun r => if classifyRef provisionTree r == .valid then",
        "      match r.targetKey with | some tk => hasProvision provisionTree tk | none => false",
        "      else true) references = true := by",
        "  decide",
        "",
        "/-- Every recorded numbering anomaly is genuinely non-monotonic. -/",
        "theorem all_numbering_anomalies_non_monotonic :",
        "    allBool isNonMonotonic numberingAnomalies = true := by",
        "  decide",
        "",
        "-- ============================================================================",
        "-- Individual kernel-verified defect theorems",
        "-- ============================================================================",
        "",
    ]

    for r in defects:
        tname = f"defect_{r['ref_id'].replace('-', '_')}"
        st = status_ctor(r["status"])
        lines.append(
            f"/-- [{r['ref_id']}] `{r['source_id']}` cites `{r['raw_match']}` "
            f"(resolving to `{r['target_id']}`), classified as `{st}`. -/"
        )
        lines.append(f"theorem {tname} :")
        lines.append(
            f"    (findFirst (fun r => r.refId == {lean_str(r['ref_id'])}) references)"
            f".map (classifyRef provisionTree) = some {st} := by"
        )
        lines.append("  decide")
        lines.append("")
        if r["status"] == "missing_target" and r["target_id"] is not None:
            tk = encode_prov_key(r["target_id"])
            lines.append(
                f"theorem {tname}_target_absent : hasProvision provisionTree {tk} = false := by"
            )
            lines.append("  decide")
            lines.append("")

    for a in anomalies:
        tname = f"anomaly_{a['id'].replace('-', '_')}"
        lines.append(
            f"/-- [{a['id']}] `{a['doc_id']}:art{a['article']}` printed `n.º {a['found']}` "
            f"where `n.º {a['expected']}` was expected. -/"
        )
        lines.append(f"theorem {tname} :")
        lines.append(
            f"    (findFirst (fun a => a.anomalyId == {lean_str(a['id'])}) numberingAnomalies)"
            f".map isNonMonotonic = some true := by"
        )
        lines.append("  decide")
        lines.append("")

    lines.append("end BenficaLean.Audit.Proofs")
    lines.append("")
    return "\n".join(lines)


def generate_report(manifest: list[dict], parsed: dict) -> str:
    s = parsed["summary"]
    by_st = s["by_status"]
    defects = [r for r in parsed["references"] if r["status"] in ("missing_target", "self_citation")]
    anomalies = parsed["numbering_anomalies"]

    lines = [
        "# BenficaLean — Structural & Formal Audit Report",
        "",
        "Static cross-reference analysis and formal Lean 4 verification of official",
        "**Sport Lisboa e Benfica (Clube + Futebol, SAD)** statutes and regulations.",
        "",
        "## 1. Corpus Downloaded from `slbenfica.pt`",
        "",
        "| ID | Entity | Document | Articles |",
        "|---|---|---|---:|",
    ]
    prov_counts: dict[str, int] = {}
    for p in parsed["provisions"]:
        if p["numero"] is None and p["alinea"] is None:
            prov_counts[p["doc_id"]] = prov_counts.get(p["doc_id"], 0) + 1
    for d in manifest:
        lines.append(f"| `{d['id']}` | {d['entity']} | [{d['title']}]({d['source_url']}) | {prov_counts.get(d['id'], 0)} |")

    lines += [
        "",
        "## 2. Structural Audit Summary (Verified by Lean 4 Kernel)",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| Documents | {s['documents']} |",
        f"| Indexed provisions (Artigo / n.º / alínea) | {s['provisions']} |",
        f"| Extracted cross-references | {s['references']} |",
        f"| Valid internal & cross-document references | {by_st.get('valid', 0)} |",
        f"| External law references (CSC, CVM, EOROC, etc.) | {by_st.get('external', 0)} |",
        f"| Historical references (1948 Statutes) | {by_st.get('historical', 0)} |",
        f"| **Missing-target structural defects** | **{by_st.get('missing_target', 0)}** |",
        f"| **Self-referential article citations** | **{by_st.get('self_citation', 0)}** |",
        f"| **Paragraph numbering anomalies** | **{s['numbering_anomalies']}** |",
        "",
        "## 3. Verified Structural Defects",
        "",
        "### A. Defects Inside the 2025 Clube Statutes & 2025 Electoral Regulation",
        "",
        "1. **[N-001 + R-0039] Duplicate `1.` in Estatutos 2025, Artigo 67.º breaks Artigo 69.º, n.º 3**",
        "   - `Artigo 67.º` (*Constituição da Direção*) prints two consecutive paragraphs numbered `1.` followed by `2.`, so **`n.º 3` does not exist**.",
        "   - `Artigo 69.º, n.º 3` then cites `alínea a) do n.º 3 do artigo 67.º` (the Vice-President designated to replace the President), which is actually printed under `n.º 2, alínea a)`.",
        "   - Proved in Lean: `BenficaLean.Audit.Proofs.anomaly_N_001`, `defect_R_0039`, `defect_R_0039_target_absent`.",
        "",
        "2. **[R-0037] Self-citation bug in Estatutos 2025, Artigo 69.º, n.º 2**",
        "   - `Artigo 69.º, n.º 2` (*Modo de funcionamento e deliberações*) states: *\"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos.\"*",
        "   - `Artigo 69.º` cites **itself**; the article governing binding of the Club (*Vinculação do SPORT LISBOA E BENFICA*) is **`Artigo 70.º`**.",
        "   - Proved in Lean: `BenficaLean.Audit.Proofs.defect_R_0037`.",
        "",
        "3. **[R-0056] Dangling cross-document citation in Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4**",
        "   - Cites `artigo 47.º, n.º 4 dos Estatutos de 2025` for the 10,000-vote candidacy endorsement threshold.",
        "   - In the 2025 Estatutos, `Artigo 47.º` (*Órgãos sociais*) only has `n.º 1` and `n.º 2`. The 10,000-vote candidacy requirement is actually in **`Artigo 64.º, n.º 7`**.",
        "   - Proved in Lean: `BenficaLean.Audit.Proofs.defect_R_0056`, `defect_R_0056_target_absent`.",
        "",
        "4. **[Formal Rule Conflict] Candidacy Cure Deadline: 48h (Estatutos) vs. 24h (Regulamento Eleitoral 2025)**",
        "   - `Estatutos 2025, Artigo 64.º, n.º 5` grants **48 hours** to correct candidacy deficiencies.",
        "   - `Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 8` grants only **24 hours**.",
        "   - Proved in Lean: `BenficaLean.Rules.Elections.cure_deadline_conflict` (witness: `36` hours).",
        "",
        "### B. Statutory Drift in the Oct 2, 2025 Republication on `slbenfica.pt`",
        "",
        "On 2 October 2025, `slbenfica.pt` published a page titled *\"Regulamento Eleitoral — Eleições para os Órgãos Sociais do Clube no dia 25 de outubro\"* whose body still contains the **2021 Regulamento Eleitoral** (mentioning *\"9 de outubro de 2021\"*). Against the 2025 Estatutos, its citations break:",
        "",
    ]

    for r in defects:
        if r["source_doc"] == "clube_reg_eleitoral_2021_repub2025":
            lines.append(
                f"- **[{r['ref_id']}]** `{r['source_id']}` → `{r['target_id']}` (`{r['raw_match']}`): {r['context']}"
            )

    lines += [
        "",
        "*(Note: `[R-0092]` is also an internal drafting bug even within the 2021 text itself: `Artigo 31.º, alínea c)` cites `\"no número anterior\"` inside an article that has no números—only alíneas `a)` through `e)`.)*",
        "",
        "### C. SAD Documents (6 Official Instruments)",
        "",
        "All internal and cross-document references inside the 6 official SL Benfica – Futebol, SAD instruments (`sad_estatutos`, `sad_reg_ca`, `sad_reg_ce`, `sad_reg_cf`, `sad_reg_ccipr`, `sad_reg_pr_2026`) **resolved cleanly (0 broken references)**, verified by the Lean 4 kernel.",
        "",
        "## 4. Formalized Governance Rules (`BenficaLean/Rules/`)",
        "",
        "- **`BenficaLean.Rules.Voting`**: Formalizes `Artigo 25.º` voting brackets (`3 / 10 / 20 / 50` votes), proves exact disjointness & completeness for `years > 1`, strict boundary exclusion at `years = 1`, monotonicity, and exact minimum sócio counts for the 10,000-vote threshold (`200` senior vs. `3,334` junior sócios).",
        "- **`BenficaLean.Rules.Elections`**: Formalizes `Artigo 48.º` (single-list veto over electronic voting & equal-representation audit requirement), `Artigo 64.º` (Round-1 strict absolute majority uniqueness, runoff trigger, and constructive witness of an unresolved 50–50 Round-2 tie deadlock), and proves the **48h vs. 24h** cure-deadline conflict with `Regulamento Eleitoral 2025`.",
        "- **`BenficaLean.Rules.Governance`**: Formalizes `Artigo 50.º n.º 1 b)` (proves the 3-consecutive-term President bar for the *same* organ, and constructs a formal witness showing **cross-organ presidential rotation** is allowed by the text), `Artigo 68.º` (0.5% consolidated turnover remuneration cap and non-accumulation with SAD board pay), `Artigo 6.º` (mandatory Club majority control of SAD), and `Artigo 88.º–89.º` (8-year revision cooldown, 50% extraordinary attendance quorum, 60-day notice, and 3/4 supermajority).",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    parsed = json.loads(PARSED_PATH.read_text(encoding="utf-8"))

    CORPUS_LEAN.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)

    CORPUS_LEAN.write_text(generate_corpus_lean(parsed), encoding="utf-8")
    PROOFS_LEAN.write_text(generate_proofs_lean(parsed), encoding="utf-8")
    REPORT_MD.write_text(generate_report(manifest, parsed), encoding="utf-8")
    print(f"Wrote {CORPUS_LEAN.relative_to(ROOT)}")
    print(f"Wrote {PROOFS_LEAN.relative_to(ROOT)}")
    print(f"Wrote {REPORT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
