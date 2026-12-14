# BenficaLean — Structural & Formal Audit Report

Static cross-reference analysis and formal Lean 4 verification of official
**Sport Lisboa e Benfica (Clube + Futebol, SAD)** statutes and regulations.

## 1. Corpus Downloaded from `slbenfica.pt`

| ID | Entity | Document | Articles |
|---|---|---|---:|
| `clube_estatutos_2025` | Clube | [Estatutos do Sport Lisboa e Benfica (Proposta Final 2025)](https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/clube/estatutos/___Novos-Estatutos-SL-Benfica-proposta-final-2025.pdf) | 97 |
| `clube_reg_eleitoral_2025` | Clube | [Regulamento Eleitoral — Eleições 2025 (publicado 03/09/2025)](https://www.slbenfica.pt/pt-pt/agora/noticias/2025/09/03/clube-benfica-regulamento-eleitoral-para-as-eleicoes-dos-orgaos-sociais-dia-25-de-outubro-2025) | 25 |
| `clube_reg_eleitoral_2021_repub2025` | Clube | [Regulamento Eleitoral (texto de 2021 republicado em 02/10/2025)](https://www.slbenfica.pt/pt-pt/agora/noticias/2025/10/02/clube-benfica-regulamento-eleitoral-para-as-eleicoes-dos-orgaos-sociais-dia-25-de-outubro) | 39 |
| `sad_estatutos` | SAD | [Estatutos da SL Benfica – Futebol, SAD](https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/estatutos.pdf) | 33 |
| `sad_reg_ca` | SAD | [Regulamento do Conselho de Administração (SAD)](https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-conselho-administracao.pdf?v=1) | 15 |
| `sad_reg_ce` | SAD | [Regulamento da Comissão Executiva (SAD)](https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-comissao-executiva.pdf?v=1) | 12 |
| `sad_reg_cf` | SAD | [Regulamento do Conselho Fiscal (SAD)](https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-conselho-fiscal.pdf) | 11 |
| `sad_reg_ccipr` | SAD | [Regulamento da Comissão de Controlo Interno e Partes Relacionadas (SAD)](https://media.slbenfica.pt/-/media/BenficaDP/Images/pdf/instituicao/sad/estatutos-regulamentos/regulamento-da-comissao-de-controlo-interno-e-partes-relacionadas.pdf) | 12 |
| `sad_reg_pr_2026` | SAD | [Regulamento sobre Transações com Partes Relacionadas e Prevenção de Conflitos de Interesses (SAD, junho 2026)](https://media.slbenfica.pt/-/media/BenficaDP/Images/pdf/instituicao/sad/estatutos-regulamentos/regulamento-transacoes-partes-relacionadas-conflitos-interesses-junho-2026.pdf) | 12 |

## 2. Structural Audit Summary (Verified by Lean 4 Kernel)

| Metric | Count |
|---|---:|
| Documents | 9 |
| Indexed provisions (Artigo / n.º / alínea) | 1307 |
| Extracted cross-references | 131 |
| Valid internal & cross-document references | 115 |
| External law references (CSC, CVM, EOROC, etc.) | 7 |
| Historical references (1948 Statutes) | 1 |
| **Missing-target structural defects** | **7** |
| **Self-referential article citations** | **1** |
| **Paragraph numbering anomalies** | **1** |

## 3. Verified Structural Defects

### A. Defects Inside the 2025 Clube Statutes & 2025 Electoral Regulation

1. **[N-001 + R-0039] Duplicate `1.` in Estatutos 2025, Artigo 67.º breaks Artigo 69.º, n.º 3**
   - `Artigo 67.º` (*Constituição da Direção*) prints two consecutive paragraphs numbered `1.` followed by `2.`, so **`n.º 3` does not exist**.
   - `Artigo 69.º, n.º 3` then cites `alínea a) do n.º 3 do artigo 67.º` (the Vice-President designated to replace the President), which is actually printed under `n.º 2, alínea a)`.
   - Proved in Lean: `BenficaLean.Audit.Proofs.anomaly_N_001`, `defect_R_0039`, `defect_R_0039_target_absent`.

2. **[R-0037] Self-citation bug in Estatutos 2025, Artigo 69.º, n.º 2**
   - `Artigo 69.º, n.º 2` (*Modo de funcionamento e deliberações*) states: *"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos."*
   - `Artigo 69.º` cites **itself**; the article governing binding of the Club (*Vinculação do SPORT LISBOA E BENFICA*) is **`Artigo 70.º`**.
   - Proved in Lean: `BenficaLean.Audit.Proofs.defect_R_0037`.

3. **[R-0056] Dangling cross-document citation in Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4**
   - Cites `artigo 47.º, n.º 4 dos Estatutos de 2025` for the 10,000-vote candidacy endorsement threshold.
   - In the 2025 Estatutos, `Artigo 47.º` (*Órgãos sociais*) only has `n.º 1` and `n.º 2`. The 10,000-vote candidacy requirement is actually in **`Artigo 64.º, n.º 7`**.
   - Proved in Lean: `BenficaLean.Audit.Proofs.defect_R_0056`, `defect_R_0056_target_absent`.

4. **[Formal Rule Conflict] Candidacy Cure Deadline: 48h (Estatutos) vs. 24h (Regulamento Eleitoral 2025)**
   - `Estatutos 2025, Artigo 64.º, n.º 5` grants **48 hours** to correct candidacy deficiencies.
   - `Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 8` grants only **24 hours**.
   - Proved in Lean: `BenficaLean.Rules.Elections.cure_deadline_conflict` (witness: `36` hours).

### B. Statutory Drift in the Oct 2, 2025 Republication on `slbenfica.pt`

On 2 October 2025, `slbenfica.pt` published a page titled *"Regulamento Eleitoral — Eleições para os Órgãos Sociais do Clube no dia 25 de outubro"* whose body still contains the **2021 Regulamento Eleitoral** (mentioning *"9 de outubro de 2021"*). Against the 2025 Estatutos, its citations break:

- **[R-0069]** `clube_reg_eleitoral_2021_repub2025:art5:n1` → `clube_estatutos_2025:art55:n2:a` (`alínea a), do n.º 2, do artigo 55.º`): 1 – Nos termos da alínea a), do n.º 2, do artigo 55.º dos Estatutos, a eleição dos Órgãos Sociais do Sport Lisboa e Benfica ocorre quadrienalmente, entre os dias 2
- **[R-0074]** `clube_reg_eleitoral_2021_repub2025:art6` → `clube_estatutos_2025:art29:n1:c` (`artigo 29.º, n.º 1, alíneas c) e d) [c)]`): mento, não tenha praticado infração disciplinar prevista no artigo 29.º, n.º 1, alíneas c) e d), e n.º 4, dos Estatutos, e que reúna todos os requisitos específicos exigidos nos Estatutos pode ser candidat
- **[R-0075]** `clube_reg_eleitoral_2021_repub2025:art6` → `clube_estatutos_2025:art29:n1:d` (`artigo 29.º, n.º 1, alíneas c) e d) [d)]`): mento, não tenha praticado infração disciplinar prevista no artigo 29.º, n.º 1, alíneas c) e d), e n.º 4, dos Estatutos, e que reúna todos os requisitos específicos exigidos nos Estatutos pode ser candidat
- **[R-0092]** `clube_reg_eleitoral_2021_repub2025:art31:c` → `clube_reg_eleitoral_2021_repub2025:art31:n0` (`no número anterior`): c) Uma vez terminado o apuramento dos votos como previsto no número anterior, será lavrada uma ata pelo Presidente da mesa, contendo o número total de votos, os votos em cada lista, os q
- **[R-0094]** `clube_reg_eleitoral_2021_repub2025:art35` → `clube_estatutos_2025:art54:n1:c` (`alínea c) do n.º 1 do artigo 54.º`): residente da Mesa da Assembleia Geral, atento o disposto na alínea c) do n.º 1 do artigo 54.º dos Estatutos, deve proclamar os eleitos imediatamente após o apuramento dos resultados eleitorais, envolvend

*(Note: `[R-0092]` is also an internal drafting bug even within the 2021 text itself: `Artigo 31.º, alínea c)` cites `"no número anterior"` inside an article that has no números—only alíneas `a)` through `e)`.)*

### C. SAD Documents (6 Official Instruments)

All internal and cross-document references inside the 6 official SL Benfica – Futebol, SAD instruments (`sad_estatutos`, `sad_reg_ca`, `sad_reg_ce`, `sad_reg_cf`, `sad_reg_ccipr`, `sad_reg_pr_2026`) **resolved cleanly (0 broken references)**, verified by the Lean 4 kernel.

## 4. Formalized Governance Rules (`BenficaLean/Rules/`)

- **`BenficaLean.Rules.Voting`**: Formalizes `Artigo 25.º` voting brackets (`3 / 10 / 20 / 50` votes), proves exact disjointness & completeness for `years > 1`, strict boundary exclusion at `years = 1`, monotonicity, and exact minimum sócio counts for the 10,000-vote threshold (`200` senior vs. `3,334` junior sócios).
- **`BenficaLean.Rules.Elections`**: Formalizes `Artigo 48.º` (single-list veto over electronic voting & equal-representation audit requirement), `Artigo 64.º` (Round-1 strict absolute majority uniqueness, runoff trigger, and constructive witness of an unresolved 50–50 Round-2 tie deadlock), and proves the **48h vs. 24h** cure-deadline conflict with `Regulamento Eleitoral 2025`.
- **`BenficaLean.Rules.Governance`**: Formalizes `Artigo 50.º n.º 1 b)` (proves the 3-consecutive-term President bar for the *same* organ, and constructs a formal witness showing **cross-organ presidential rotation** is allowed by the text), `Artigo 68.º` (0.5% consolidated turnover remuneration cap and non-accumulation with SAD board pay), `Artigo 6.º` (mandatory Club majority control of SAD), and `Artigo 88.º–89.º` (8-year revision cooldown, 50% extraordinary attendance quorum, 60-day notice, and 3/4 supermajority).
