# BenficaLean — Relatório de Auditoria Estrutural e Verificação Formal

Análise estática de remissões e verificação formal em **Lean 4** dos estatutos e regulamentos oficiais do
**Sport Lisboa e Benfica (Clube e Futebol, SAD)**.

## 1. Corpus Obtido de `slbenfica.pt`

| ID | Entidade | Documento | Artigos |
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

## 2. Resumo da Auditoria Estrutural (Verificada pelo Kernel do Lean 4)

| Métrica | Quantidade |
|---|---:|
| Documentos | 9 |
| Disposições indexadas (Artigo / n.º / alínea) | 1307 |
| Remissões extraídas | 131 |
| Remissões internas e entre documentos válidas | 115 |
| Remissões para legislação externa (CSC, CVM, EOROC, etc.) | 7 |
| Remissões históricas (Estatutos de 1948) | 1 |
| **Defeitos estruturais por destino inexistente** | **7** |
| **Autorreferências ao próprio artigo** | **1** |
| **Anomalias de numeração de parágrafos** | **1** |

## 3. Defeitos Estruturais Comprovados

### A. Defeitos nos Estatutos 2025 e no Regulamento Eleitoral 2025

1. **[N-001 + R-0039] Numeração duplicada `1.` nos Estatutos 2025, Artigo 67.º quebra o Artigo 69.º, n.º 3**
   - O `Artigo 67.º` (*Constituição da Direção*) apresenta dois números consecutivos numerados `1.` seguidos de `2.`, pelo que **não existe `n.º 3`**.
   - O `Artigo 69.º, n.º 3` remete depois para `alínea a) do n.º 3 do artigo 67.º` (o Vice-Presidente substituto do Presidente), norma que consta na realidade na `alínea a) do n.º 2`.
   - Provado em Lean: `BenficaLean.Audit.Proofs.anomaly_N_001`, `defect_R_0039`, `defect_R_0039_target_absent`.

2. **[R-0037] Erro de autorreferência nos Estatutos 2025, Artigo 69.º, n.º 2**
   - O `Artigo 69.º, n.º 2` (*Modo de funcionamento e deliberações*) dispõe: *"sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no **artigo 69.º** destes Estatutos."*
   - O `Artigo 69.º` cita-se **a si próprio**; o artigo relativo à vinculação do Clube (*Vinculação do SPORT LISBOA E BENFICA*) é o **`Artigo 70.º`**.
   - Provado em Lean: `BenficaLean.Audit.Proofs.defect_R_0037`.

3. **[R-0056] Remissão inexistente no Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 4**
   - Cita o `artigo 47.º, n.º 4 dos Estatutos de 2025` para o limiar de 10 000 votos na subscrição de candidaturas.
   - Nos Estatutos de 2025, o `Artigo 47.º` (*Órgãos sociais*) tem apenas `n.º 1` e `n.º 2`. A exigência dos 10 000 votos está no **`Artigo 64.º, n.º 7`**.
   - Provado em Lean: `BenficaLean.Audit.Proofs.defect_R_0056`, `defect_R_0056_target_absent`.

4. **[Conflito Normativo Formal] Prazo de correção de candidaturas: 48h (Estatutos) vs. 24h (Regulamento Eleitoral 2025)**
   - Os `Estatutos 2025, Artigo 64.º, n.º 5` concedem **48 horas** para correção de deficiências na apresentação das candidaturas.
   - O `Regulamento Eleitoral 2025 (03/09/2025), Artigo 5.º, n.º 8` concede apenas **24 horas**.
   - Provado em Lean: `BenficaLean.Rules.Elections.cure_deadline_conflict` (testemunha: `36` horas).

### B. Desatualização na Republicação de 02/10/2025 em `slbenfica.pt`

A 2 de outubro de 2025, `slbenfica.pt` publicou uma notícia intitulada *"Regulamento Eleitoral do Sport Lisboa e Benfica — Eleições para os Órgãos Sociais do Clube no dia 25 de outubro"* cujo texto corresponde ainda ao **Regulamento Eleitoral de 2021** (mencionando *"9 de outubro de 2021"*). Confrontado com os Estatutos de 2025, as suas remissões falham:

- **[R-0069]** `clube_reg_eleitoral_2021_repub2025:art5:n1` → `clube_estatutos_2025:art55:n2:a` (`alínea a), do n.º 2, do artigo 55.º`): 1 – Nos termos da alínea a), do n.º 2, do artigo 55.º dos Estatutos, a eleição dos Órgãos Sociais do Sport Lisboa e Benfica ocorre quadrienalmente, entre os dias 2
- **[R-0074]** `clube_reg_eleitoral_2021_repub2025:art6` → `clube_estatutos_2025:art29:n1:c` (`artigo 29.º, n.º 1, alíneas c) e d) [c)]`): mento, não tenha praticado infração disciplinar prevista no artigo 29.º, n.º 1, alíneas c) e d), e n.º 4, dos Estatutos, e que reúna todos os requisitos específicos exigidos nos Estatutos pode ser candidat
- **[R-0075]** `clube_reg_eleitoral_2021_repub2025:art6` → `clube_estatutos_2025:art29:n1:d` (`artigo 29.º, n.º 1, alíneas c) e d) [d)]`): mento, não tenha praticado infração disciplinar prevista no artigo 29.º, n.º 1, alíneas c) e d), e n.º 4, dos Estatutos, e que reúna todos os requisitos específicos exigidos nos Estatutos pode ser candidat
- **[R-0092]** `clube_reg_eleitoral_2021_repub2025:art31:c` → `clube_reg_eleitoral_2021_repub2025:art31:n0` (`no número anterior`): c) Uma vez terminado o apuramento dos votos como previsto no número anterior, será lavrada uma ata pelo Presidente da mesa, contendo o número total de votos, os votos em cada lista, os q
- **[R-0094]** `clube_reg_eleitoral_2021_repub2025:art35` → `clube_estatutos_2025:art54:n1:c` (`alínea c) do n.º 1 do artigo 54.º`): residente da Mesa da Assembleia Geral, atento o disposto na alínea c) do n.º 1 do artigo 54.º dos Estatutos, deve proclamar os eleitos imediatamente após o apuramento dos resultados eleitorais, envolvend

*(Nota: `[R-0092]` é também um erro de redação interno no próprio texto de 2021: o `Artigo 31.º, alínea c)` cita `"no número anterior"` num artigo que não tem números — apenas alíneas `a)` a `e)`.)*

### C. Documentos da SAD (6 Instrumentos Oficiais)

Todas as remissões internas e entre documentos nos 6 instrumentos oficiais da SL Benfica – Futebol, SAD (`sad_estatutos`, `sad_reg_ca`, `sad_reg_ce`, `sad_reg_cf`, `sad_reg_ccipr`, `sad_reg_pr_2026`) **resolveram sem erros (0 referências quebradas)**, conforme verificado pelo *kernel* do Lean 4.

## 4. Regras de Governação Formalizadas (`BenficaLean/Rules/`)

- **`BenficaLean.Rules.Voting`**: Formaliza os escalões de votos do `Artigo 25.º` (`3 / 10 / 20 / 50` votos), prova a partição exata e ausência de sobreposições para `dias > 365`, a exclusão estrita a 1 ano exato, a monotonicidade e os mínimos de sócios necessários para perfazer 10 000 votos (`200` sócios de 50 votos vs. `3 334` sócios de 3 votos).
- **`BenficaLean.Rules.Elections`**: Formaliza o `Artigo 48.º` (poder de veto de uma única lista sobre o voto eletrónico), o `Artigo 64.º` (unicidade do vencedor por maioria absoluta na 1.ª volta e testemunha construtiva de empate `50%–50%` na 2.ª volta sem regra de desempate) e prova o conflito **48h vs. 24h** com o `Regulamento Eleitoral 2025`.
- **`BenficaLean.Rules.Governance`**: Formaliza o `Artigo 50.º, n.º 1, alínea b)` (prova o impedimento de 4.º mandato consecutivo como Presidente no *mesmo* órgão e constrói provas formais de que a **rotação entre órgãos** e os **Vice-Presidentes** não são impedidos pela redação), o `Artigo 68.º` (teto de `0,5%` da faturação consolidada e não-acumulação com remuneração na SAD), o `Artigo 6.º` (controlo maioritário obrigatório do Clube na SAD) e os `Artigos 88.º–89.º` (prazo de 8 anos, quórum extraordinário de 50%, convocatória com 60 dias e maioria de `3/4`).
