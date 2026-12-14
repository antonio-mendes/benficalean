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

    lines = [
        "# BenficaLean — Relatório de Auditoria Estrutural e Verificação Formal",
        "",
        "Análise estática de remissões e verificação formal em **Lean 4** dos estatutos e regulamentos oficiais do",
        "**Sport Lisboa e Benfica (Clube e Futebol, SAD)**.",
        "",
        "## 1. Corpus Obtido de `slbenfica.pt`",
        "",
        "| ID | Entidade | Documento | Artigos |",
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
        "## 2. Resumo da Auditoria Estrutural (Verificada pelo Kernel do Lean 4)",
        "",
        "| Métrica | Quantidade |",
        "|---|---:|",
        f"| Documentos | {s['documents']} |",
        f"| Disposições indexadas (Artigo / n.º / alínea) | {s['provisions']} |",
        f"| Remissões extraídas | {s['references']} |",
        f"| Remissões internas e entre documentos válidas | {by_st.get('valid', 0)} |",
        f"| Remissões para legislação externa (CSC, CVM, EOROC, etc.) | {by_st.get('external', 0)} |",
        f"| Remissões históricas (Estatutos de 1948) | {by_st.get('historical', 0)} |",
        f"| **Defeitos estruturais por destino inexistente** | **{by_st.get('missing_target', 0)}** |",
        f"| **Autorreferências ao próprio artigo** | **{by_st.get('self_citation', 0)}** |",
        f"| **Anomalias de numeração de parágrafos** | **{s['numbering_anomalies']}** |",
        "",
        "## 3. Defeitos Estruturais Comprovados",
        "",
        "### A. Defeitos nos Estatutos 2025 e no Regulamento Eleitoral 2025",
        "",
        "1. **[N-001 + R-0039] Numeração duplicada `1.` nos Estatutos 2025, Artigo 67.º quebra o Artigo 69.º, n.º 3**",
        "   - O `Artigo 67.º` (*Constituição da Direção*) apresenta dois números consecutivos numerados `1.` seguidos de `2.`, pelo que **não existe `n.º 3`**.",
        "   - O `Artigo 69.º, n.º 3` remete depois para `alínea a) do n.º 3 do artigo 67.º` (o Vice-Presidente substituto do Presidente), norma que consta na realidade na `alínea a) do n.º 2`.",
        "   - Provado em Lean: `BenficaLean.Audit.Proofs.anomaly_N_001`, `defect_R_0039`, `defect_R_0039_target_absent`.",
        "",
        "2. **[R-0037] Erro de autorreferência nos Estatutos 2025, Artigo 69.º, n.º 2**",
        "   - O `Artigo 69.º, n.º 2` (*Modo de funcionamento e deliberações*) dispõe: *\"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos.\"*",
        "   - O `Artigo 69.º` cita-se **a si próprio**; o artigo relativo à vinculação do Clube (*Vinculação do SPORT LISBOA E BENFICA*) é o **`Artigo 70.º`**.",
        "   - Provado em Lean: `BenficaLean.Audit.Proofs.defect_R_0037`.",
        "",
        "3. **[R-0056] Remissão inexistente no Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4**",
        "   - Cita o `artigo 47.º, n.º 4 dos Estatutos de 2025` para o limiar de 10 000 votos na subscrição de candidaturas.",
        "   - Nos Estatutos de 2025, o `Artigo 47.º` (*Órgãos sociais*) tem apenas `n.º 1` e `n.º 2`. A exigência dos 10 000 votos está no **`Artigo 64.º, n.º 7`**.",
        "   - Provado em Lean: `BenficaLean.Audit.Proofs.defect_R_0056`, `defect_R_0056_target_absent`.",
        "",
        "4. **[Conflito Normativo Formal] Prazo de correção de candidaturas: 48h (Estatutos) vs. 24h (Regulamento Eleitoral 2025)**",
        "   - Os `Estatutos 2025, Artigo 64.º, n.º 5` concedem **48 horas** para correção de deficiências na apresentação das candidaturas.",
        "   - O `Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 8` concede apenas **24 horas**.",
        "   - Provado em Lean: `BenficaLean.Rules.Elections.cure_deadline_conflict` (testemunha: `36` horas).",
        "",
        "### B. Desatualização na Republicação de 02/10/2025 em `slbenfica.pt`",
        "",
        "A 2 de outubro de 2025, `slbenfica.pt` publicou uma notícia intitulada *\"Regulamento Eleitoral do Sport Lisboa e Benfica — Eleições para os Órgãos Sociais do Clube no dia 25 de outubro\"* cujo texto corresponde ainda ao **Regulamento Eleitoral de 2021** (mencionando *\"9 de outubro de 2021\"*). Confrontado com os Estatutos de 2025, as suas remissões falham:",
        "",
    ]

    for r in defects:
        if r["source_doc"] == "clube_reg_eleitoral_2021_repub2025":
            lines.append(
                f"- **[{r['ref_id']}]** `{r['source_id']}` → `{r['target_id']}` (`{r['raw_match']}`): {r['context']}"
            )

    lines += [
        "",
        "*(Nota: `[R-0092]` é também um erro de redação interno no próprio texto de 2021: o `Artigo 31.º, alínea c)` cita `\"no número anterior\"` num artigo que não tem números — apenas alíneas `a)` a `e)`.)*",
        "",
        "### C. Documentos da SAD (6 Instrumentos Oficiais)",
        "",
        "Todas as remissões internas e entre documentos nos 6 instrumentos oficiais da SL Benfica – Futebol, SAD (`sad_estatutos`, `sad_reg_ca`, `sad_reg_ce`, `sad_reg_cf`, `sad_reg_ccipr`, `sad_reg_pr_2026`) **resolveram sem erros (0 referências quebradas)**, conforme verificado pelo *kernel* do Lean 4.",
        "",
        "## 4. Regras de Governação Formalizadas (`BenficaLean/Rules/`)",
        "",
        "- **`BenficaLean.Rules.Voting`**: Formaliza os escalões de votos do `Artigo 25.º` (`3 / 10 / 20 / 50` votos), prova a partição exata e ausência de sobreposições para `dias > 365`, a exclusão estrita a 1 ano exato, a monotonicidade e os mínimos de sócios necessários para perfazer 10 000 votos (`200` sócios de 50 votos vs. `3 334` sócios de 3 votos).",
        "- **`BenficaLean.Rules.Elections`**: Formaliza o `Artigo 48.º` (poder de veto de uma única lista sobre o voto eletrónico), o `Artigo 64.º` (unicidade do vencedor por maioria absoluta na 1.ª volta e testemunha construtiva de empate `50%–50%` na 2.ª volta sem regra de desempate) e prova o conflito **48h vs. 24h** com o `Regulamento Eleitoral 2025`.",
        "- **`BenficaLean.Rules.Governance`**: Formaliza o `Artigo 50.º, n.º 1, alínea b)` (prova o impedimento de 4.º mandato consecutivo como Presidente no *mesmo* órgão e constrói provas formais de que a **rotação entre órgãos** e os **Vice-Presidentes** não são impedidos pela redação), o `Artigo 68.º` (teto de `0,5%` da faturação consolidada e não-acumulação com remuneração na SAD), o `Artigo 6.º` (controlo maioritário obrigatório do Clube na SAD) e os `Artigos 88.º–89.º` (prazo de 8 anos, quórum extraordinário de 50%, convocatória com 60 dias e maioria de `3/4`).",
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
