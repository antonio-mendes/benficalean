# benficalean

Verificação formal e análise estática de remissões nos estatutos e regulamentos do **Sport Lisboa e Benfica** (Clube e Futebol, SAD) em **Lean 4**.

**[Visualizador Interativo (GitHub Pages)](https://antonio-mendes.github.io/benficalean/)** · **[Relatório Completo](reports/audit_report.md)**

Inspirado no projeto [portugalean](https://github.com/microchipgnu/portugalean), o `benficalean` combina duas camadas de verificação formal — ambas validadas diretamente pelo *kernel* do Lean 4 com **zero `sorry`**, **zero `native_decide`** e **zero axiomas personalizados**:

1. **Auditoria Estrutural de Remissões (`BenficaLean.Audit`)**: Analisa 9 documentos oficiais públicos do Clube e da SAD (`1 307` disposições em `256` artigos), extrai todas as remissões internas e entre documentos, indexa todas as normas numa árvore binária de pesquisa equilibrada e prova cada remissão válida, referência quebrada, autorreferência e anomalia de numeração no *kernel* do Lean 4.
2. **Regras como Código (`BenficaLean.Rules`)**: Formaliza normas substantivas dos *Estatutos do Sport Lisboa e Benfica (2025)* e do *Regulamento Eleitoral 2025* — escalões de votos, unanimidade para voto eletrónico, maioria absoluta e segunda volta, limitação de mandatos, teto remuneratório, controlo maioritário da SAD e quóruns de revisão estatutária — para provar propriedades e detetar casos-limite e conflitos normativos.

> **Aviso:** Este é um projeto independente de análise técnica e métodos formais. **Não** é uma publicação oficial do Sport Lisboa e Benfica nem da SL Benfica – Futebol, SAD, e os seus resultados não constituem aconselhamento jurídico. Os textos vinculativos são os documentos oficiais publicados pelo Clube e pela SAD.

---

## Corpus Auditado

Os 9 documentos oficiais foram obtidos diretamente de `slbenfica.pt` / `media.slbenfica.pt` (ver [`data/manifest.json`](data/manifest.json) para os URLs de origem e somas de verificação SHA-256):

| ID | Entidade | Documento | Artigos |
|---|---|---|---:|
| `clube_estatutos_2025` | Clube | Estatutos do Sport Lisboa e Benfica (Proposta Final 2025) | 97 |
| `clube_reg_eleitoral_2025` | Clube | Regulamento Eleitoral — Eleições 2025 (publicado a 03/09/2025) | 25 |
| `clube_reg_eleitoral_2021_repub2025` | Clube | Regulamento Eleitoral (texto de 2021 republicado a 02/10/2025) | 39 |
| `sad_estatutos` | SAD | Estatutos da SL Benfica – Futebol, SAD | 33 |
| `sad_reg_ca` | SAD | Regulamento do Conselho de Administração | 15 |
| `sad_reg_ce` | SAD | Regulamento da Comissão Executiva | 12 |
| `sad_reg_cf` | SAD | Regulamento do Conselho Fiscal | 11 |
| `sad_reg_ccipr` | SAD | Regulamento da Comissão de Controlo Interno e Partes Relacionadas | 12 |
| `sad_reg_pr_2026` | SAD | Regulamento sobre Transações com Partes Relacionadas e Prevenção de Conflitos de Interesses (junho 2026) | 12 |

---

## Principais Conclusões

### 1. Defeitos Estruturais e Remissões Quebradas (`BenficaLean.Audit.Proofs`)

Das **131** remissões extraídas (**115** válidas, **7** para legislação externa e **1** remissão histórica para os Estatutos de 1948), o *kernel* do Lean 4 comprova **8 defeitos estruturais** e **1 anomalia de numeração**:

- **Numeração duplicada `1.` nos Estatutos 2025, Artigo 67.º quebra o Artigo 69.º, n.º 3** (`anomaly_N_001`, `defect_R_0039`): O `Artigo 67.º` (*Constituição da Direção*) tem dois números consecutivos numerados como `1.`, seguidos de `2.`, pelo que **não existe `n.º 3`**. O `Artigo 69.º, n.º 3` remete para a *"alínea a) do n.º 3 do artigo 67.º"* (norma que, na redação impressa, consta na `alínea a) do n.º 2`).
- **Erro de autorreferência nos Estatutos 2025, Artigo 69.º, n.º 2** (`defect_R_0037`): Dispõe *"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos"* — citando-se a si próprio (*Modo de funcionamento e deliberações*) em vez do **`Artigo 70.º`** (*Vinculação do SPORT LISBOA E BENFICA*).
- **Remissão inexistente no Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4** (`defect_R_0056`): Cita o *"artigo 47.º, n.º 4 dos Estatutos de 2025"* para a exigência de subscrição por sócios que representem pelo menos 10 000 votos. O `Artigo 47.º` (*Órgãos sociais*) tem apenas `n.º 1` e `n.º 2`; a regra dos 10 000 votos encontra-se no **`Artigo 64.º, n.º 7`**.
- **Texto antigo de 2021 republicado a 02/10/2025 em `slbenfica.pt`** (`defect_R_0069`, `defect_R_0074`, `defect_R_0075`, `defect_R_0094`): Uma página publicada a 2 de outubro de 2025 para as eleições de 25 de outubro de 2025 contém o texto do Regulamento Eleitoral de 2021 (referindo ainda *"9 de outubro de 2021"*), quebrando as remissões para os `Artigos 29.º`, `54.º n.º 1 c)` e `55.º n.º 2 a)` face aos Estatutos de 2025. Contém também um erro interno (`defect_R_0092`): o `Artigo 31.º, alínea c)` remete para *"no número anterior"* num artigo sem números (apenas alíneas `a)` a `e)`).
- **Benfica SAD (6 documentos):** **0** remissões quebradas — todas as referências internas e entre regulamentos da SAD resolvem corretamente.

### 2. Propriedades Formais e Conflitos Normativos (`BenficaLean.Rules`)

| Módulo | Normas Formalizadas | Principais Teoremas e Provas |
|---|---|---|
| [`Voting.lean`](BenficaLean/Rules/Voting.lean) | Estatutos `Art. 25.º`, `61.º n.º 3`, `64.º n.º 7` | Os escalões de votos (`3 / 10 / 20 / 50`) particionam `dias > 365` sem sobreposições; exclusão estrita a exatamente 1 ano (`365` dias → `0` votos, pois *"mais de um ano"* é estrito); monotonicidade; o limiar de 10 000 votos exige no mínimo `200` sócios de 50 votos ou `3 334` sócios de 3 votos. |
| [`Elections.lean`](BenficaLean/Rules/Elections.lean) | Estatutos `Art. 48.º`, `64.º` + Reg. Eleitoral 2025 `Art. 5.º n.º 8` | Poder de veto de uma única lista concorrente sobre o voto eletrónico (`single_list_vetoes_electronic_voting`); unicidade do vencedor por maioria absoluta na 1.ª volta (`round1_winner_unique`); demonstração construtiva de que um empate exato `50%–50%` na 2.ª volta não tem critério de desempate no `Art. 64.º`; **conflito normativo**: prazo de **48 horas** nos Estatutos vs. **24 horas** no Regulamento Eleitoral 2025 para correção de irregularidades de candidaturas (`cure_deadline_conflict`, testemunha: `36h`). |
| [`Governance.lean`](BenficaLean/Rules/Governance.lean) | Estatutos `Art. 6.º`, `50.º`, `59.º`, `67.º`, `68.º`, `73.º`, `88.º–90.º` | Proibição de 4.º mandato consecutivo como Presidente no mesmo órgão (`three_term_direcao_president_barred_from_direcao`); **prova construtiva de rotação entre órgãos** (`three_term_direcao_president_may_run_for_mag` — um Presidente da Direção após 3 mandatos pode candidatar-se de imediato à MAG, Conselho Fiscal ou Comissão de Remunerações) e não-cobertura de Vice-Presidentes (`three_term_vp_not_barred`); teto remuneratório de `0,5%` da faturação consolidada e não-acumulação com remuneração em sociedades participadas; garantia de controlo maioritário do Clube na SAD; prazo de 8 anos e maioria qualificada de `3/4` nas revisões estatutárias. |

O relatório completo com transcrições das normas encontra-se em [`reports/audit_report.md`](reports/audit_report.md), e o visualizador interativo em português (pensado para qualquer sócio, sem necessidade de conhecer Lean) está em [`docs/index.html`](docs/index.html) (`make site`).

---

## Como Executar

Requisitos:
- [elan](https://github.com/leanprover/elan) (a versão do Lean está fixada em `lean-toolchain`: `v4.36.0`)
- Python 3.9+ (`uv` com `pypdf` e `cryptography` apenas se pretender re-extrair os PDFs em `data/raw/`)

```bash
# Verificação offline (usa os dados normalizados e provas Lean incluídos no repositório)
make test    # Testes unitários e de regressão em Python
make check   # Compila todas as provas Lean 4 e audita ausência de sorry/axiom/native_decide

# Reconstrução completa a partir dos documentos oficiais em slbenfica.pt
make all     # fetch -> extract -> audit -> test -> check
```

## Estrutura do Repositório

```text
.
├── BenficaLean.lean               # Módulo raiz da biblioteca Lean 4
├── BenficaLean/
│   ├── Audit/
│   │   ├── Types.lean             # Árvore BST (ProvTree) e classificador decidível de remissões
│   │   ├── Corpus.lean            # Dataset gerado (1 307 disposições, 131 remissões)
│   │   └── Proofs.lean            # Provas geradas verificadas pelo kernel do Lean 4
│   └── Rules/
│       ├── Voting.lean            # Artigo 25.º (escalões de votos e limiar dos 10 000 votos)
│       ├── Elections.lean         # Artigos 48.º, 64.º e conflito com o Reg. Eleitoral 2025
│       ├── Governance.lean        # Limite de mandatos, remuneração, controlo da SAD e revisões
│       └── All.lean               # Reexporta todos os módulos de regras
├── data/
│   ├── manifest.json              # URLs oficiais e checksums SHA-256 dos documentos
│   └── parsed.json                # Disposições, remissões e anomalias normalizadas
├── reports/
│   └── audit_report.md            # Relatório legível da auditoria com citações
├── scripts/
│   ├── fetch.py                   # Descarrega os PDFs e páginas HTML oficiais
│   ├── extract.py                 # Extrai texto limpo dos PDFs e HTMLs
│   ├── parse_and_audit.py         # Segmenta artigos/números/alíneas e audita remissões
│   └── generate_lean.py           # Gera os módulos Lean de auditoria e o relatório Markdown
├── tests/
│   └── test_audit.py              # Testes unitários e de regressão
├── Makefile
├── lakefile.toml
└── lean-toolchain
```

## Licença

O código e as formalizações em Lean 4 estão licenciados sob a [Licença MIT](LICENSE). Os textos estatutários e regulamentares originais pertencem ao Sport Lisboa e Benfica / SL Benfica – Futebol, SAD e não são redistribuídos em `data/raw/`.
