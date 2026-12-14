# benficalean

Formal verification and static cross-reference analysis of **Sport Lisboa e Benfica** (Clube & Futebol, SAD) statutes and regulations in **Lean 4**.

Inspired by [portugalean](https://github.com/microchipgnu/portugalean), `benficalean` combines two layers of formal verification—both checked directly by the Lean 4 kernel with **zero `sorry`**, **zero `native_decide`**, and **zero custom axioms**:

1. **Structural Cross-Reference Audit (`BenficaLean.Audit`)**: Parses 9 official public Clube and SAD documents (`1,307` provisions across `256` articles), extracts every internal and cross-document citation, encodes all provisions into a balanced BST, and proves every valid citation, broken link, self-citation, and paragraph-numbering anomaly inside the Lean 4 kernel.
2. **Rules as Code (`BenficaLean.Rules`)**: Formalizes substantive governance rules of the 2025 *Estatutos do Sport Lisboa e Benfica* and the *Regulamento Eleitoral 2025*—voting brackets, electoral unanimity & two-round majorities, term limits, remuneration caps, SAD majority control, and statutory revision quorums—to prove invariants and uncover edge cases and norm conflicts.

> **Disclaimer:** This is an independent technical and formal-methods project. It is **not** an official publication of Sport Lisboa e Benfica or SL Benfica – Futebol, SAD, and its findings are not legal advice. Authoritative texts are the official documents published by the Club and SAD.

---

## Corpus Audited

All 9 source instruments are fetched directly from `slbenfica.pt` / `media.slbenfica.pt` (see [`data/manifest.json`](data/manifest.json) for URLs and SHA-256 checksums):

| ID | Entity | Document | Articles |
|---|---|---|---:|
| `clube_estatutos_2025` | Clube | Estatutos do Sport Lisboa e Benfica (Proposta Final 2025) | 97 |
| `clube_reg_eleitoral_2025` | Clube | Regulamento Eleitoral — Eleições 2025 (publicado 03/09/2025) | 25 |
| `clube_reg_eleitoral_2021_repub2025` | Clube | Regulamento Eleitoral (texto de 2021 republicado em 02/10/2025) | 39 |
| `sad_estatutos` | SAD | Estatutos da SL Benfica – Futebol, SAD | 33 |
| `sad_reg_ca` | SAD | Regulamento do Conselho de Administração | 15 |
| `sad_reg_ce` | SAD | Regulamento da Comissão Executiva | 12 |
| `sad_reg_cf` | SAD | Regulamento do Conselho Fiscal | 11 |
| `sad_reg_ccipr` | SAD | Regulamento da Comissão de Controlo Interno e Partes Relacionadas | 12 |
| `sad_reg_pr_2026` | SAD | Regulamento sobre Transações com Partes Relacionadas e Conflitos de Interesses (junho 2026) | 12 |

---

## Main Findings

### 1. Structural & Cross-Reference Defects (`BenficaLean.Audit.Proofs`)

Out of **131** extracted cross-references (**115** valid, **7** external law, **1** historical 1948 citation), the Lean 4 kernel verifies **8 structural defects** and **1 paragraph-numbering anomaly**:

- **Duplicate `1.` in Estatutos 2025, Artigo 67.º breaks Artigo 69.º, n.º 3** (`anomaly_N_001`, `defect_R_0039`): `Artigo 67.º` (*Constituição da Direção*) prints two consecutive paragraphs numbered `1.` followed by `2.`, so `n.º 3` does not exist. `Artigo 69.º, n.º 3` cites *"alínea a) do n.º 3 do artigo 67.º"* (actually printed under `n.º 2, alínea a)`).
- **Self-citation in Estatutos 2025, Artigo 69.º, n.º 2** (`defect_R_0037`): States *"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos"*—citing itself instead of **`Artigo 70.º`** (*Vinculação do SPORT LISBOA E BENFICA*).
- **Dangling citation in Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4** (`defect_R_0056`): Cites *"artigo 47.º, n.º 4 dos Estatutos de 2025"* for the 10,000-vote candidacy requirement. `Artigo 47.º` (*Órgãos sociais*) only has `n.º 1` and `n.º 2`; the 10,000-vote rule is in **`Artigo 64.º, n.º 7`**.
- **Stale 2021 text republished on `02/10/2025` on `slbenfica.pt`** (`defect_R_0069`, `defect_R_0074`, `defect_R_0075`, `defect_R_0094`): A `02/10/2025` page titled for the 25 October 2025 elections contains the 2021 regulation (still citing *"9 de outubro de 2021"*), breaking its citations to Estatutos `Art. 29.º`, `Art. 54.º n.º 1 c)`, and `Art. 55.º n.º 2 a)`. It also contains an internal drafting bug (`defect_R_0092`): `Artigo 31.º, alínea c)` cites *"no número anterior"* in an article that has no números.
- **Benfica SAD (6 instruments):** **0** broken references.

### 2. Formalized Governance Properties & Conflicts (`BenficaLean.Rules`)

| Module | Statutory Rules Formalized | Key Proved Theorems & Witnesses |
|---|---|---|
| [`Voting.lean`](BenficaLean/Rules/Voting.lean) | Estatutos `Art. 25.º`, `61.º n.º 3`, `64.º n.º 7` | Voting brackets (`3/10/20/50`) partition `days > 365` with zero overlap; strict exclusion at exactly 1 year (`365` days → `0` votes); monotonicity; 10,000-vote threshold requires `≥ 200` senior (50-vote) or `3,334` junior (3-vote) sócios. |
| [`Elections.lean`](BenficaLean/Rules/Elections.lean) | Estatutos `Art. 48.º`, `64.º` + Reg. Eleitoral 2025 `Art. 5.º n.º 8` | Single-list veto over electronic voting (`single_list_vetoes_electronic_voting`); uniqueness of Round-1 absolute majority winner (`round1_winner_unique`); constructive witness of unresolved 50–50 Round-2 tie (`round2_exact_tie_has_no_absolute_majority`); **norm conflict**: **48h** candidacy cure window in Estatutos vs. **24h** in Regulamento Eleitoral 2025 (`cure_deadline_conflict`, witness `36h`). |
| [`Governance.lean`](BenficaLean/Rules/Governance.lean) | Estatutos `Art. 6.º`, `50.º`, `59.º`, `67.º`, `68.º`, `73.º`, `88.º–90.º` | 3-term President bar on the same organ (`three_term_direcao_president_barred_from_direcao`); **formal witness of cross-organ presidential rotation** (`three_term_direcao_president_may_run_for_mag`) and VP non-coverage (`three_term_vp_not_barred`); 0.5% turnover remuneration cap & SAD non-accumulation; Club majority control prevents rival majority in SAD; 8-year revision cooldown & 3/4 blocking minority. |

See the full evidence report in [`reports/audit_report.md`](reports/audit_report.md).

---

## Quickstart

Requirements:
- [elan](https://github.com/leanprover/elan) (Lean version is pinned in `lean-toolchain`: `v4.36.0`)
- Python 3.9+ (`uv` with `pypdf` + `cryptography` only if re-extracting PDFs from `data/raw/`)

```bash
# Offline verification (uses committed parsed dataset & Lean proofs)
make test    # Python unit & regression tests
make check   # Build all Lean 4 proofs + audit for zero sorry/axiom/native_decide

# Full end-to-end rebuild from official slbenfica.pt sources
make all     # fetch -> extract -> audit -> test -> check
```

## Repository Layout

```text
.
├── BenficaLean.lean               # Root Lean library module
├── BenficaLean/
│   ├── Audit/
│   │   ├── Types.lean             # ProvTree BST & decidable reference classifier
│   │   ├── Corpus.lean            # Generated dataset (1,307 provisions, 131 refs)
│   │   └── Proofs.lean            # Generated Lean 4 kernel proofs of all audit facts
│   └── Rules/
│       ├── Voting.lean            # Artigo 25.º voting weights & thresholds
│       ├── Elections.lean         # Artigo 48.º, 64.º & Reg. Eleitoral 2025 conflict
│       ├── Governance.lean        # Term limits, remuneration cap, SAD control, revisions
│       └── All.lean               # Re-exports all rule modules
├── data/
│   ├── manifest.json              # Source URLs & SHA-256 checksums of official docs
│   └── parsed.json                # Normalized provisions, references & anomalies
├── reports/
│   └── audit_report.md            # Human-readable audit report with quotes
├── scripts/
│   ├── fetch.py                   # Download official public PDFs & HTMLs
│   ├── extract.py                 # Extract clean text from PDFs & HTMLs
│   ├── parse_and_audit.py         # Parse provisions & audit cross-references
│   └── generate_lean.py           # Emit Lean 4 audit modules & Markdown report
├── tests/
│   └── test_audit.py              # Parser, auditor & key-bijection tests
├── Makefile
├── lakefile.toml
└── lean-toolchain
```

## License

Code and Lean formalizations are licensed under the [MIT License](LICENSE). Source statutory and regulatory texts remain the property of Sport Lisboa e Benfica / SL Benfica – Futebol, SAD and are not redistributed in `data/raw/`.
