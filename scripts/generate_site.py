#!/usr/bin/env python3
"""Generate a self-contained, SL Benfica-styled Portuguese HTML visualizer at docs/index.html."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data" / "manifest.json"
PARSED_PATH = ROOT / "data" / "parsed.json"
OUT_HTML = ROOT / "docs" / "index.html"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def build_html(manifest: list[dict], parsed: dict) -> str:
    summary = parsed["summary"]
    by_status = summary["by_status"]
    provs = parsed["provisions"]
    refs = parsed["references"]

    # Per-document stats
    doc_stats = []
    max_provs = 1
    for d in manifest:
        did = d["id"]
        d_provs = [p for p in provs if p["doc_id"] == did]
        d_arts = [p for p in d_provs if p["numero"] is None and p["alinea"] is None]
        d_refs = [r for r in refs if r["source_doc"] == did]
        d_defects = [r for r in d_refs if r["status"] in ("missing_target", "self_citation")]
        d_anoms = [a for a in parsed["numbering_anomalies"] if a["doc_id"] == did]
        max_provs = max(max_provs, len(d_provs))
        doc_stats.append(
            {
                "id": did,
                "entity": d["entity"],
                "title": d["title"],
                "url": d["source_url"],
                "articles": len(d_arts),
                "provisions": len(d_provs),
                "refs": len(d_refs),
                "defects": len(d_defects) + len(d_anoms),
                "has_conflict": did == "clube_reg_eleitoral_2025",
            }
        )

    total_articles = sum(x["articles"] for x in doc_stats)
    total_valid = by_status.get("valid", 0)
    total_refs = summary["references"]
    total_defects = by_status.get("missing_target", 0) + by_status.get("self_citation", 0) + summary["numbering_anomalies"]

    # Curated plain-Portuguese findings cards (backed 1-to-1 by Lean 4 theorems)
    findings = [
        {
            "id": "F-01",
            "category": "estatutos",
            "badge": "Numeração + Remissão Quebrada",
            "badge_class": "badge-red",
            "doc": "Estatutos 2025 · Artigo 67.º e Artigo 69.º, n.º 3",
            "title": "O Artigo 67.º tem dois números «1.» seguidos — e quebra a remissão do Artigo 69.º",
            "plain": "Na redação oficial do Artigo 67.º (Constituição da Direção), aparecem dois parágrafos consecutivos numerados como «1.» seguidos de «2.». Por causa desse salto, não existe n.º 3. Dois artigos depois, o Artigo 69.º, n.º 3 remete para a «alínea a) do n.º 3 do artigo 67.º» para indicar quem substitui o Presidente da Direção — uma norma que não existe sob esse número.",
            "quote_bad": "Artigo 67.º: «1. A Direção é constituída (...) 1. O Presidente da Direção terá obrigatoriamente (...) 2. (...) a) Designar o Vice-Presidente que substitua o presidente...»\nArtigo 69.º, n.º 3: «...substituído pelo Vice-Presidente, designado nos termos da alínea a) do n.º 3 do artigo 67.º»",
            "fix": "Renumerar o segundo «1.» do Artigo 67.º para «2.» e o atual «2.» para «3.», restaurando automaticamente a validade da remissão no Artigo 69.º, n.º 3.",
            "lean": "BenficaLean.Audit.Proofs.anomaly_N_001 · defect_R_0039",
        },
        {
            "id": "F-02",
            "category": "estatutos",
            "badge": "Autorreferência Errada",
            "badge_class": "badge-red",
            "doc": "Estatutos 2025 · Artigo 69.º, n.º 2",
            "title": "O Artigo 69.º cita-se a si próprio em vez do Artigo 70.º (Vinculação do Clube)",
            "plain": "O Artigo 69.º regula o «Modo de funcionamento e deliberações» da Direção. No seu n.º 2, para salvaguardar quando o Clube fica validamente obrigado perante terceiros, o texto remete para o próprio «artigo 69.º» — quando as regras de vinculação do Clube estão no artigo seguinte, o Artigo 70.º.",
            "quote_bad": "Artigo 69.º, n.º 2: «...sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no artigo 69.º destes Estatutos.»",
            "fix": "Corrigir «artigo 69.º» para «artigo 70.º» (Vinculação do SPORT LISBOA E BENFICA).",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0037",
        },
        {
            "id": "F-03",
            "category": "eleitoral2025",
            "badge": "Conflito Normativo",
            "badge_class": "badge-gold",
            "doc": "Estatutos 2025 (Art. 64.º, n.º 5) vs. Reg. Eleitoral 2025 (Art. 5.º, n.º 8)",
            "title": "Prazo para corrigir candidaturas: Estatutos dão 48 horas, Regulamento Eleitoral só dá 24 horas",
            "plain": "Existe uma contradição direta entre a lei fundamental do Clube e o Regulamento Eleitoral publicado a 3 de setembro de 2025. Se uma candidatura tiver uma irregularidade formal e a corrigir ao fim de 36 horas, está dentro do prazo pelos Estatutos mas fora do prazo pelo Regulamento.",
            "quote_bad": "Estatutos 2025, Art. 64.º, n.º 5: «...dando um prazo de quarenta e oito horas para a correção de qualquer deficiência...»\nReg. Eleitoral 2025, Art. 5.º, n.º 8: «Em caso de irregularidades formais, a mesa concederá um prazo de 24 horas...»",
            "fix": "Sendo os Estatutos hierarquicamente superiores, o Regulamento Eleitoral deve alinhar o prazo de correção para 48 horas.",
            "lean": "BenficaLean.Rules.Elections.cure_deadline_conflict (testemunha: 36h)",
        },
        {
            "id": "F-04",
            "category": "eleitoral2025",
            "badge": "Remissão Inexistente",
            "badge_class": "badge-red",
            "doc": "Regulamento Eleitoral 2025 (03/09/2025) · Artigo 5.º, n.º 4",
            "title": "Regulamento Eleitoral cita um «Artigo 47.º, n.º 4» dos Estatutos de 2025 que não existe",
            "plain": "Ao exigir que cada lista de candidatura seja subscrita por sócios que representem pelo menos 10 000 votos, o Regulamento Eleitoral de 2025 invoca o «artigo 47.º, n.º 4 dos Estatutos de 2025». Porém, o Artigo 47.º (Órgãos sociais) só tem dois números (n.º 1 e n.º 2).",
            "quote_bad": "Reg. Eleitoral 2025, Art. 5.º, n.º 4: «...representando na sua totalidade, pelo menos, 10 000 votos, nos termos do artigo 47.º, n.º 4 dos Estatutos de 2025.»",
            "fix": "A norma dos 10 000 votos para propositura de candidaturas consta no Artigo 64.º, n.º 7 dos Estatutos de 2025.",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0056 · defect_R_0056_target_absent",
        },
        {
            "id": "F-05",
            "category": "repub2021",
            "badge": "Texto Desatualizado (5 erros)",
            "badge_class": "badge-dark",
            "doc": "slbenfica.pt (publicado a 02/10/2025) · Artigos 5.º, 6.º, 31.º e 35.º",
            "title": "A página de 2 de outubro de 2025 para as eleições de 25 de outubro republicou o regulamento de 2021",
            "plain": "Numa publicação oficial de 02/10/2025 intitulada para as eleições de 25 de outubro de 2025, o corpo do texto corresponde ainda ao Regulamento Eleitoral de 2021 (chegando a referir «9 de outubro de 2021»). Face aos Estatutos de 2025, falham 4 remissões (Artigos 29.º, 54.º n.º 1 c) e 55.º n.º 2 a)), além de um erro interno no Artigo 31.º alínea c), que cita «o número anterior» num artigo sem números.",
            "quote_bad": "Preâmbulo (02/10/2025): «...visa regular as próximas eleições (...) a realizar no dia 9 de outubro de 2021...»\nArt. 31.º, c): «...como previsto no número anterior...» (o Artigo 31.º só tem alíneas a) a e), não tem números).",
            "fix": "Substituir ou arquivar a página de 02/10/2025, apontando os sócios apenas para o Regulamento Eleitoral de 2025.",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0069 · R_0074 · R_0075 · R_0092 · R_0094",
        },
        {
            "id": "F-06",
            "category": "lacunas",
            "badge": "Lacuna Lógica Provada",
            "badge_class": "badge-gold",
            "doc": "Estatutos 2025 · Artigo 50.º, n.º 1, alínea b) e Artigo 64.º, n.º 2–3",
            "title": "Três lacunas estruturais encontradas na formalização matemática das regras",
            "plain": "Ao traduzir as regras dos Estatutos de 2025 para matemática pura, o Lean 4 construiu contraexemplos concretos para três situações não fechadas no texto: (1) um Presidente com 3 mandatos consecutivos na Direção pode candidatar-se logo no 4.º mandato à Presidência da Mesa da AG, Conselho Fiscal ou Comissão de Remunerações; (2) Vice-Presidentes não têm qualquer limite de mandatos; (3) um empate exato 50%–50% numa 2.ª volta eleitoral não tem critério de desempate previsto no Artigo 64.º.",
            "quote_bad": "Art. 50.º, n.º 1, b): «...sendo que o impedimento apenas abrange candidaturas ao órgão em que exerceram o mandato.»\nArt. 64.º, n.º 2: «...considerando-se eleitas as listas que obtiverem a maioria absoluta dos votos validamente expressos.»",
            "fix": "Decisões de desenho estatutário a clarificar numa futura revisão ou no Regulamento Eleitoral (em especial o desempate em 2.ª volta).",
            "lean": "Governance.three_term_direcao_president_may_run_for_mag · Elections.round2_exact_tie_has_no_absolute_majority",
        },
    ]

    findings_html_parts = []
    for f in findings:
        findings_html_parts.append(
            f"""
        <article class="finding-card" data-category="{esc(f['category'])}">
          <div class="finding-head">
            <span class="badge {esc(f['badge_class'])}">{esc(f['badge'])}</span>
            <span class="finding-doc">{esc(f['doc'])}</span>
          </div>
          <h3>{esc(f['title'])}</h3>
          <p class="finding-plain">{esc(f['plain'])}</p>
          <div class="compare-grid">
            <div class="quote-box quote-bad">
              <div class="quote-label">Texto oficial encontrado</div>
              <pre>{esc(f['quote_bad'])}</pre>
            </div>
            <div class="quote-box quote-fix">
              <div class="quote-label">Diagnóstico / Correção</div>
              <p>{esc(f['fix'])}</p>
            </div>
          </div>
          <div class="lean-foot">
            <span class="lean-pill">Lean 4 verificado</span>
            <code>{esc(f['lean'])}</code>
          </div>
        </article>"""
        )

    corpus_rows = []
    for ds in doc_stats:
        pct = max(4, round((ds["provisions"] / max_provs) * 100))
        if ds["defects"] == 0 and not ds["has_conflict"]:
            status_badge = '<span class="status-ok">0 erros</span>'
            bar_cls = "bar-sad" if ds["entity"] == "SAD" else "bar-ok"
        elif ds["has_conflict"]:
            status_badge = f'<span class="status-warn">{ds["defects"]} erro + 1 conflito</span>'
            bar_cls = "bar-warn"
        else:
            lbl = "erro" if ds["defects"] == 1 else "erros"
            status_badge = f'<span class="status-err">{ds["defects"]} {lbl}</span>'
            bar_cls = "bar-err"

        ent_cls = "ent-clube" if ds["entity"] == "Clube" else "ent-sad"
        corpus_rows.append(
            f"""
          <div class="doc-row">
            <div class="doc-meta">
              <div class="doc-title-line">
                <span class="ent-tag {ent_cls}">{esc(ds['entity'])}</span>
                <a href="{esc(ds['url'])}" target="_blank" rel="noopener noreferrer">{esc(ds['title'])}</a>
              </div>
              <div class="doc-sub">{ds['articles']} artigos · {ds['provisions']} disposições · {ds['refs']} remissões</div>
            </div>
            <div class="doc-bar-wrap">
              <div class="doc-bar-track">
                <div class="doc-bar-fill {bar_cls}" style="width: {pct}%"></div>
              </div>
              <div class="doc-status">{status_badge}</div>
            </div>
          </div>"""
        )

    return f"""<!DOCTYPE html>
<html lang="pt-PT">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>benficalean — Auditoria Formal aos Estatutos e Regulamentos do SL Benfica</title>
  <style>
    :root {{
      --slb-red: #D4001A;
      --slb-red-dark: #8B0010;
      --slb-red-deep: #5A000A;
      --slb-gold: #C9A23F;
      --slb-gold-soft: #F7F1DF;
      --slb-ink: #171416;
      --slb-muted: #5C5559;
      --slb-surface: #FFFFFF;
      --slb-surface-2: #FBF9F7;
      --slb-border: #E8E1DF;
      --slb-ok: #137333;
      --slb-ok-bg: #E6F4EA;
      --slb-warn: #8A5A00;
      --slb-warn-bg: #FEF6E0;
      --slb-err-bg: #FDECEE;
      --radius-lg: 14px;
      --radius-md: 10px;
      --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      --font-serif: Georgia, "Iowan Old Style", "Palatino Linotype", serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    * {{ box-sizing: border-box; }}

    html, body {{
      margin: 0;
      padding: 0;
      font-family: var(--font-sans);
      color: var(--slb-ink);
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }}

    .page {{
      max-width: 980px;
      margin: 0 auto;
      padding: 8px 0 28px;
    }}

    /* ===== HERO ===== */
    .hero {{
      position: relative;
      overflow: hidden;
      background: linear-gradient(135deg, var(--slb-red) 0%, var(--slb-red-dark) 58%, var(--slb-red-deep) 100%);
      color: #FFFFFF;
      border-radius: var(--radius-lg);
      padding: 26px 26px 22px;
      border-bottom: 4px solid var(--slb-gold);
      box-shadow: 0 10px 28px rgba(139, 0, 16, 0.22);
    }}

    .hero-top {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: nowrap;
    }}

    .hero-copy {{
      min-width: 0;
      flex: 1;
    }}

    .hero-eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #F8E5A8;
      margin-bottom: 8px;
    }}

    .hero-eyebrow .dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--slb-gold);
      display: inline-block;
    }}

    .hero h1 {{
      margin: 0 0 8px;
      font-family: var(--font-serif);
      font-size: clamp(24px, 4vw, 34px);
      line-height: 1.15;
      letter-spacing: -0.01em;
      color: #FFFFFF;
    }}

    .hero-lead {{
      margin: 0;
      max-width: 650px;
      font-size: 14.5px;
      color: rgba(255, 255, 255, 0.92);
    }}

    .shield-mark {{
      flex-shrink: 0;
      width: 58px;
      height: 66px;
      opacity: 0.95;
    }}

    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
      margin-top: 20px;
    }}

    .kpi-card {{
      background: rgba(255, 255, 255, 0.11);
      border: 1px solid rgba(255, 255, 255, 0.2);
      border-radius: var(--radius-md);
      padding: 12px 13px;
      backdrop-filter: blur(4px);
    }}

    .kpi-num {{
      font-family: var(--font-serif);
      font-size: 26px;
      font-weight: 700;
      line-height: 1.1;
      color: #FFFFFF;
    }}

    .kpi-num.gold {{ color: #FCE49C; }}

    .kpi-label {{
      font-size: 12px;
      font-weight: 600;
      color: rgba(255, 255, 255, 0.95);
      margin-top: 3px;
    }}

    .kpi-sub {{
      font-size: 11px;
      color: rgba(255, 255, 255, 0.74);
      margin-top: 2px;
    }}

    /* ===== SECTIONS ===== */
    .section {{
      margin-top: 20px;
      background: var(--slb-surface);
      border: 1px solid var(--slb-border);
      border-radius: var(--radius-lg);
      padding: 20px 22px;
    }}

    .section-head {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
      padding-bottom: 10px;
      border-bottom: 2px solid #F2ECEA;
    }}

    .section-head h2 {{
      margin: 0;
      font-family: var(--font-serif);
      font-size: 20px;
      color: var(--slb-ink);
      display: flex;
      align-items: center;
      gap: 9px;
    }}

    .section-head h2::before {{
      content: "";
      width: 4px;
      height: 18px;
      border-radius: 2px;
      background: var(--slb-red);
      display: inline-block;
    }}

    .section-kicker {{
      font-size: 12px;
      color: var(--slb-muted);
    }}

    /* ===== PLAIN EXPLAINER ===== */
    .steps-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }}

    .step-box {{
      background: var(--slb-surface-2);
      border: 1px solid var(--slb-border);
      border-top: 3px solid var(--slb-gold);
      border-radius: var(--radius-md);
      padding: 13px 14px;
    }}

    .step-num {{
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--slb-red-dark);
      margin-bottom: 4px;
    }}

    .step-box h3 {{
      margin: 0 0 5px;
      font-size: 14.5px;
      color: var(--slb-ink);
    }}

    .step-box p {{
      margin: 0;
      font-size: 13px;
      color: var(--slb-muted);
    }}

    /* ===== FILTERS & FINDINGS ===== */
    .filter-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-bottom: 14px;
    }}

    .filter-btn {{
      appearance: none;
      border: 1px solid var(--slb-border);
      background: var(--slb-surface-2);
      color: var(--slb-ink);
      font-size: 12px;
      font-weight: 600;
      padding: 5px 10px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}

    .filter-btn:hover {{
      border-color: var(--slb-red);
      color: var(--slb-red);
    }}

    .filter-btn.active {{
      background: var(--slb-red);
      border-color: var(--slb-red);
      color: #FFFFFF;
    }}

    .findings-list {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .finding-card {{
      background: var(--slb-surface-2);
      border: 1px solid var(--slb-border);
      border-left: 4px solid var(--slb-red);
      border-radius: var(--radius-md);
      padding: 15px 16px;
    }}

    .finding-card[data-category="lacunas"] {{
      border-left-color: var(--slb-gold);
    }}

    .finding-card[data-category="repub2021"] {{
      border-left-color: #3A3438;
    }}

    .finding-card.hidden {{ display: none; }}

    .finding-head {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 7px;
    }}

    .badge {{
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      padding: 3px 9px;
      border-radius: 999px;
    }}

    .badge-red {{ background: var(--slb-err-bg); color: var(--slb-red-dark); }}
    .badge-gold {{ background: var(--slb-warn-bg); color: var(--slb-warn); }}
    .badge-dark {{ background: #ECE9EB; color: #2B2629; }}

    .finding-doc {{
      font-size: 12px;
      font-weight: 600;
      color: var(--slb-muted);
    }}

    .finding-card h3 {{
      margin: 0 0 6px;
      font-size: 15.5px;
      line-height: 1.3;
      color: var(--slb-ink);
    }}

    .finding-plain {{
      margin: 0 0 11px;
      font-size: 13.5px;
      color: #352F33;
    }}

    .compare-grid {{
      display: grid;
      grid-template-columns: 1.2fr 1fr;
      gap: 10px;
    }}

    .quote-box {{
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 12.5px;
    }}

    .quote-bad {{
      background: #FFFFFF;
      border: 1px solid #F0C9CE;
    }}

    .quote-fix {{
      background: var(--slb-gold-soft);
      border: 1px solid #E5D4A1;
    }}

    .quote-label {{
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      margin-bottom: 5px;
      color: var(--slb-red-dark);
    }}

    .quote-fix .quote-label {{ color: #745300; }}

    .quote-box pre {{
      margin: 0;
      white-space: pre-wrap;
      font-family: var(--font-serif);
      font-style: italic;
      font-size: 12.5px;
      color: #2B2528;
      line-height: 1.45;
    }}

    .quote-box p {{
      margin: 0;
      color: #2B2528;
    }}

    .lean-foot {{
      margin-top: 10px;
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      font-size: 11.5px;
      color: var(--slb-muted);
    }}

    .lean-pill {{
      background: var(--slb-ok-bg);
      color: var(--slb-ok);
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 10.5px;
    }}

    .lean-foot code {{
      font-family: var(--font-mono);
      font-size: 11px;
      background: #F1ECEB;
      padding: 2px 6px;
      border-radius: 5px;
      color: #3D3539;
      word-break: break-all;
    }}

    /* ===== CORPUS CHART ===== */
    .corpus-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .doc-row {{
      display: grid;
      grid-template-columns: 1.4fr 1fr;
      gap: 14px;
      align-items: center;
      padding: 9px 11px;
      border-radius: 8px;
      background: var(--slb-surface-2);
      border: 1px solid #EFEAE8;
    }}

    .doc-title-line {{
      display: flex;
      align-items: center;
      gap: 7px;
      flex-wrap: wrap;
      font-size: 13px;
      font-weight: 600;
    }}

    .doc-title-line a {{
      color: var(--slb-ink);
      text-decoration: none;
    }}

    .doc-title-line a:hover {{
      color: var(--slb-red);
      text-decoration: underline;
    }}

    .ent-tag {{
      font-size: 10px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      padding: 2px 6px;
      border-radius: 4px;
    }}

    .ent-clube {{ background: var(--slb-red); color: #FFFFFF; }}
    .ent-sad {{ background: #262124; color: #F5DF98; }}

    .doc-sub {{
      font-size: 11.5px;
      color: var(--slb-muted);
      margin-top: 2px;
    }}

    .doc-bar-wrap {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .doc-bar-track {{
      flex: 1;
      height: 10px;
      background: #EAE3E1;
      border-radius: 999px;
      overflow: hidden;
    }}

    .doc-bar-fill {{
      height: 100%;
      border-radius: 999px;
    }}

    .bar-sad {{ background: linear-gradient(90deg, #C9A23F, #A88022); }}
    .bar-ok {{ background: var(--slb-ok); }}
    .bar-warn {{ background: #D9822B; }}
    .bar-err {{ background: var(--slb-red); }}

    .doc-status {{
      min-width: 118px;
      text-align: right;
      font-size: 11.5px;
      font-weight: 700;
    }}

    .status-ok {{
      background: var(--slb-ok-bg);
      color: var(--slb-ok);
      padding: 3px 8px;
      border-radius: 999px;
    }}

    .status-warn {{
      background: var(--slb-warn-bg);
      color: var(--slb-warn);
      padding: 3px 8px;
      border-radius: 999px;
    }}

    .status-err {{
      background: var(--slb-err-bg);
      color: var(--slb-red-dark);
      padding: 3px 8px;
      border-radius: 999px;
    }}

    /* ===== INTERACTIVE SIMULATORS ===== */
    .sim-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }}

    .sim-panel {{
      background: var(--slb-surface-2);
      border: 1px solid var(--slb-border);
      border-radius: var(--radius-md);
      padding: 15px 16px;
    }}

    .sim-panel h3 {{
      margin: 0 0 4px;
      font-size: 15px;
      color: var(--slb-ink);
    }}

    .sim-desc {{
      margin: 0 0 12px;
      font-size: 12.5px;
      color: var(--slb-muted);
    }}

    .slider-row {{
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }}

    input[type="range"] {{
      flex: 1;
      accent-color: var(--slb-red);
      cursor: pointer;
    }}

    .preset-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 12px;
    }}

    .preset-btn {{
      font-size: 11.5px;
      padding: 4px 9px;
      border-radius: 999px;
      border: 1px solid var(--slb-border);
      background: #FFFFFF;
      color: var(--slb-ink);
      cursor: pointer;
      font-weight: 600;
    }}

    .preset-btn:hover {{
      border-color: var(--slb-red);
      color: var(--slb-red);
    }}

    .vote-result {{
      background: #FFFFFF;
      border: 1px solid var(--slb-border);
      border-left: 4px solid var(--slb-red);
      border-radius: 8px;
      padding: 11px 13px;
    }}

    .vote-big {{
      font-family: var(--font-serif);
      font-size: 24px;
      font-weight: 700;
      color: var(--slb-red-dark);
    }}

    .vote-detail {{
      font-size: 12.5px;
      color: #352F33;
      margin-top: 4px;
    }}

    .tiers-mini {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-top: 10px;
    }}

    .tier-chip {{
      text-align: center;
      padding: 6px 4px;
      border-radius: 6px;
      background: #F1ECEB;
      font-size: 11px;
      color: var(--slb-muted);
      border: 1px solid transparent;
    }}

    .tier-chip strong {{ display: block; font-size: 13px; color: var(--slb-ink); }}
    .tier-chip.active {{
      background: var(--slb-red);
      color: #FFFFFF;
      border-color: var(--slb-red-dark);
    }}
    .tier-chip.active strong {{ color: #FCE49C; }}

    .select-group {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-bottom: 12px;
    }}

    .select-group label {{
      font-size: 12px;
      font-weight: 700;
      color: var(--slb-ink);
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}

    .select-group select {{
      font-family: var(--font-sans);
      font-size: 13px;
      padding: 7px 9px;
      border-radius: 7px;
      border: 1px solid var(--slb-border);
      background: #FFFFFF;
      color: var(--slb-ink);
    }}

    .term-result {{
      border-radius: 8px;
      padding: 11px 13px;
      font-size: 13px;
    }}

    .term-blocked {{
      background: var(--slb-err-bg);
      border: 1px solid #F0C9CE;
      color: var(--slb-red-dark);
    }}

    .term-allowed {{
      background: var(--slb-warn-bg);
      border: 1px solid #E5D4A1;
      color: #6B4700;
    }}

    /* ===== RULES GRID ===== */
    .rules-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin-top: 14px;
    }}

    .rule-tile {{
      background: var(--slb-surface-2);
      border: 1px solid var(--slb-border);
      border-radius: var(--radius-md);
      padding: 13px 14px;
    }}

    .rule-tile h4 {{
      margin: 0 0 5px;
      font-size: 14px;
      color: var(--slb-red-dark);
    }}

    .rule-tile p {{
      margin: 0;
      font-size: 12.8px;
      color: #352F33;
    }}

    /* ===== FOOTER ===== */
    .footer {{
      margin-top: 18px;
      padding: 14px 18px;
      border-radius: var(--radius-md);
      background: #1B1719;
      color: rgba(255, 255, 255, 0.85);
      font-size: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      border-top: 3px solid var(--slb-gold);
    }}

    .footer a {{
      color: #FCE49C;
      text-decoration: none;
      font-weight: 600;
    }}

    .footer a:hover {{ text-decoration: underline; }}

    @media (max-width: 520px) {{
      .hero-top {{ flex-wrap: wrap; }}
    }}

    @media (max-width: 680px) {{
      .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .steps-grid {{ grid-template-columns: 1fr; }}
      .compare-grid {{ grid-template-columns: 1fr; }}
      .doc-row {{ grid-template-columns: 1fr; }}
      .sim-grid {{ grid-template-columns: 1fr; }}
      .rules-grid {{ grid-template-columns: 1fr; }}
      .doc-status {{ text-align: left; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <!-- HERO -->
    <header class="hero">
      <div class="hero-top">
        <div class="hero-copy">
          <div class="hero-eyebrow"><span class="dot"></span> E Pluribus Unum · Auditoria Formal Independente</div>
          <h1>benficalean</h1>
          <p class="hero-lead">
            Radiografia matemática aos Estatutos e Regulamentos oficiais do <strong>Sport Lisboa e Benfica</strong> (Clube e Futebol, SAD) —
            cada remissão quebrada, conflito de prazos e lacuna nas regras é verificada por computador com rigor matemático.
          </p>
        </div>
        <svg class="shield-mark" viewBox="0 0 64 74" fill="none" aria-label="Escudo estilizado SLB">
          <path d="M32 3L59 13V34C59 52 47 64 32 71C17 64 5 52 5 34V13L32 3Z" fill="rgba(255,255,255,0.12)" stroke="#E3C167" stroke-width="2.5"/>
          <path d="M32 9L53 17V34C53 48 43 58 32 64C21 58 11 48 11 34V17L32 9Z" fill="rgba(139,0,16,0.55)" stroke="rgba(255,255,255,0.35)" stroke-width="1"/>
          <path d="M12 31H52" stroke="#E3C167" stroke-width="2"/>
          <path d="M32 14L44 26H20L32 14Z" fill="#E3C167" opacity="0.92"/>
          <text x="32" y="49" text-anchor="middle" fill="#FFFFFF" font-family="Georgia, serif" font-size="14" font-weight="700" letter-spacing="1">SLB</text>
        </svg>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-num">{summary['documents']}</div>
          <div class="kpi-label">Documentos Oficiais</div>
          <div class="kpi-sub">3 do Clube · 6 da SAD</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-num">{f"{summary['provisions']:,}".replace(",", " ")}</div>
          <div class="kpi-label">Disposições Indexadas</div>
          <div class="kpi-sub">{total_articles} artigos · n.ºs e alíneas</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-num">{total_valid} / {total_refs}</div>
          <div class="kpi-label">Remissões Válidas</div>
          <div class="kpi-sub">0 erros nos 6 docs da SAD</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-num gold">{total_defects + 1}</div>
          <div class="kpi-label">Anomalias &amp; Conflitos</div>
          <div class="kpi-sub">{by_status.get('missing_target', 0) + by_status.get('self_citation', 0)} remissões · 1 numeração · 1 conflito</div>
        </div>
      </div>
    </header>

    <!-- PLAIN-LANGUAGE EXPLAINER -->
    <section class="section">
      <div class="section-head">
        <h2>Como funciona esta verificação?</h2>
        <span class="section-kicker">Explicado sem linguagem técnica</span>
      </div>
      <div class="steps-grid">
        <div class="step-box">
          <div class="step-num">Passo 1 · Leitura</div>
          <h3>Catálogo completo dos textos</h3>
          <p>Descarregámos os 9 documentos públicos de <strong>slbenfica.pt</strong> e separámos cada artigo, número e alínea em 1 307 peças identificadas.</p>
        </div>
        <div class="step-box">
          <div class="step-num">Passo 2 · Prova Matemática</div>
          <h3>Um «árbitro» que não se engana</h3>
          <p>Usámos o <strong>Lean 4</strong> (um verificador matemático de provas) para testar cada <em>«nos termos do artigo X»</em>. Se o Lean aceita a prova, o erro está mesmo no texto.</p>
        </div>
        <div class="step-box">
          <div class="step-num">Passo 3 · Teste às Regras</div>
          <h3>Caça a conflitos e lacunas</h3>
          <p>Traduzimos regras de votos, eleições, mandatos e remunerações para equações lógicas para ver onde os documentos se contradizem ou deixam buracos.</p>
        </div>
      </div>
    </section>

    <!-- FINDINGS -->
    <section class="section">
      <div class="section-head">
        <h2>Principais Descobertas</h2>
        <span class="section-kicker">Cada ponto com prova verificada em Lean 4</span>
      </div>

      <div class="filter-bar" role="tablist" aria-label="Filtrar descobertas">
        <button class="filter-btn active" data-filter="all">Todas (6)</button>
        <button class="filter-btn" data-filter="estatutos">Estatutos 2025 (2)</button>
        <button class="filter-btn" data-filter="eleitoral2025">Reg. Eleitoral 2025 (2)</button>
        <button class="filter-btn" data-filter="repub2021">Republicação 2021 (1)</button>
        <button class="filter-btn" data-filter="lacunas">Lacunas Lógicas (1)</button>
      </div>

      <div class="findings-list">
        {"".join(findings_html_parts)}
      </div>
    </section>

    <!-- CORPUS COVERAGE -->
    <section class="section">
      <div class="section-head">
        <h2>O que foi analisado (Clube vs. SAD)</h2>
        <span class="section-kicker">Dimensão em disposições e estado das remissões</span>
      </div>
      <div class="corpus-list">
        {"".join(corpus_rows)}
      </div>
    </section>

    <!-- INTERACTIVE SIMULATORS -->
    <section class="section">
      <div class="section-head">
        <h2>Simulador das Regras dos Estatutos 2025</h2>
        <span class="section-kicker">Experimente diretamente as fórmulas formalizadas em Lean 4</span>
      </div>

      <div class="sim-grid">
        <!-- Voting calculator -->
        <div class="sim-panel">
          <h3>Calculadora de Votos (Artigo 25.º)</h3>
          <p class="sim-desc">Veja como a antiguidade define os votos de um sócio efetivo/correspondente com quotas em dia.</p>

          <div class="slider-row">
            <input id="yearsSlider" type="range" min="0" max="40" step="0.5" value="1" aria-label="Anos de filiação" />
            <strong id="yearsLabel" style="min-width:74px; text-align:right; font-size:13px;">1,0 anos</strong>
          </div>

          <div class="preset-row">
            <button class="preset-btn" data-years="1">1 ano exato</button>
            <button class="preset-btn" data-years="3">3 anos</button>
            <button class="preset-btn" data-years="8">8 anos</button>
            <button class="preset-btn" data-years="15">15 anos</button>
            <button class="preset-btn" data-years="26">26 anos</button>
          </div>

          <div class="vote-result">
            <div class="vote-big" id="voteValue">0 votos</div>
            <div class="vote-detail" id="voteExplain">
              Caso-limite provado: com exatamente 1 ano (365 dias) o sócio tem <strong>0 votos</strong> porque o Artigo 25.º exige «mais de um ano» (estrito).
            </div>
          </div>

          <div class="tiers-mini">
            <div class="tier-chip" id="tierA"><strong>3</strong>1–5 anos</div>
            <div class="tier-chip" id="tierB"><strong>10</strong>5–10 anos</div>
            <div class="tier-chip" id="tierC"><strong>20</strong>10–25 anos</div>
            <div class="tier-chip" id="tierD"><strong>50</strong>+25 anos</div>
          </div>
        </div>

        <!-- Term limit simulator -->
        <div class="sim-panel">
          <h3>Teste ao Limite de Mandatos (Artigo 50.º, n.º 1, b))</h3>
          <p class="sim-desc">Após 3 mandatos consecutivos (12 anos), o sócio pode recandidatar-se no 4.º mandato?</p>

          <div class="select-group">
            <label>
              Cargo exercido nos últimos 3 mandatos:
              <select id="pastRole">
                <option value="pres_dir">Presidente da Direção</option>
                <option value="pres_mag">Presidente da Mesa da AG</option>
                <option value="pres_cf">Presidente do Conselho Fiscal</option>
                <option value="vp_dir">Vice-Presidente da Direção</option>
              </select>
            </label>
            <label>
              Órgão a que se candidata no 4.º mandato:
              <select id="targetOrgan">
                <option value="dir">Direção</option>
                <option value="mag" selected>Mesa da Assembleia Geral</option>
                <option value="cf">Conselho Fiscal</option>
                <option value="cr">Comissão de Remunerações</option>
              </select>
            </label>
          </div>

          <div id="termBox" class="term-result term-allowed"></div>
        </div>
      </div>

      <div class="rules-grid">
        <div class="rule-tile">
          <h4>Voto Eletrónico · Veto de 1 Lista (Art. 48.º)</h4>
          <p>O voto físico em urna é obrigatório. O voto eletrónico exige <strong>unanimidade</strong> de todas as listas concorrentes — basta <strong>uma única lista</strong> opor-se para ficar interdito.</p>
        </div>
        <div class="rule-tile">
          <h4>2.ª Volta Eleitoral · Empate 50–50 (Art. 64.º)</h4>
          <p>A 1.ª volta exige maioria absoluta estrita (garantindo no máximo 1 vencedor). Se duas listas empatarem exatamente 50%–50% na 2.ª volta, o texto <strong>não prevê critério de desempate</strong>.</p>
        </div>
        <div class="rule-tile">
          <h4>Remuneração da Direção &amp; SAD (Art. 68.º)</h4>
          <p>O total de remunerações da Direção não pode exceder <strong>0,5%</strong> da faturação consolidada das sociedades participadas, e <strong>não é acumulável</strong> com remuneração de administrador da SAD.</p>
        </div>
        <div class="rule-tile">
          <h4>Controlo da SAD &amp; Revisão (Art. 6.º e 88.º–89.º)</h4>
          <p>O Clube tem de deter sempre <strong>mais de 50%</strong> do capital e votos da SAD. Revisões estatutárias exigem <strong>8 anos</strong> (ou quórum extraordinário de 50% dos sócios), 60 dias de pré-aviso e maioria de <strong>3/4</strong>.</p>
        </div>
      </div>
    </section>

    <footer class="footer">
      <div>
        <strong>benficalean</strong> · Projeto independente (não oficial, não constitui parecer jurídico) · Inspirado em
        <a href="https://github.com/microchipgnu/portugalean" target="_blank" rel="noopener noreferrer">portugalean</a>
      </div>
      <div>
        Código e provas Lean 4:
        <a href="https://github.com/antonio-mendes/benficalean" target="_blank" rel="noopener noreferrer">github.com/antonio-mendes/benficalean</a>
      </div>
    </footer>
  </div>

  <script>
    // Filter findings
    const filterBtns = document.querySelectorAll(".filter-btn");
    const cards = document.querySelectorAll(".finding-card");
    filterBtns.forEach((btn) => {{
      btn.addEventListener("click", () => {{
        filterBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const f = btn.dataset.filter;
        cards.forEach((c) => {{
          c.classList.toggle("hidden", f !== "all" && c.dataset.category !== f);
        }});
      }});
    }});

    // Voting calculator (Artigo 25.º)
    const slider = document.getElementById("yearsSlider");
    const yearsLabel = document.getElementById("yearsLabel");
    const voteValue = document.getElementById("voteValue");
    const voteExplain = document.getElementById("voteExplain");
    const tiers = {{
      A: document.getElementById("tierA"),
      B: document.getElementById("tierB"),
      C: document.getElementById("tierC"),
      D: document.getElementById("tierD"),
    }};

    function updateVotes(y) {{
      yearsLabel.textContent = y.toFixed(1).replace(".", ",") + " anos";
      Object.values(tiers).forEach((el) => el.classList.remove("active"));
      let votes = 0;
      let msg = "";
      if (y <= 1) {{
        votes = 0;
        msg = y === 1
          ? "Caso-limite provado: com exatamente 1 ano (365 dias) o sócio tem <strong>0 votos</strong> porque o Artigo 25.º exige «mais de um ano» (estrito)."
          : "Com menos de 1 ano de filiação, o sócio ainda não tem capacidade eleitoral ativa (<strong>0 votos</strong>).";
      }} else if (y <= 5) {{
        votes = 3;
        tiers.A.classList.add("active");
        msg = "Escalão a) (mais de 1 até 5 anos). São necessários <strong>3 334 sócios</strong> deste escalão para perfazer 10 000 votos.";
      }} else if (y <= 10) {{
        votes = 10;
        tiers.B.classList.add("active");
        msg = "Escalão b) (mais de 5 até 10 anos). São necessários <strong>1 000 sócios</strong> deste escalão para perfazer 10 000 votos.";
      }} else if (y <= 25) {{
        votes = 20;
        tiers.C.classList.add("active");
        msg = "Escalão c) (mais de 10 até 25 anos). São necessários <strong>500 sócios</strong> deste escalão para perfazer 10 000 votos.";
      }} else {{
        votes = 50;
        tiers.D.classList.add("active");
        msg = "Escalão d) (mais de 25 anos). Bastam <strong>200 sócios</strong> deste escalão para perfazer o limiar de 10 000 votos.";
      }}
      voteValue.textContent = votes + (votes === 1 ? " voto" : " votos");
      voteExplain.innerHTML = msg;
    }}

    slider.addEventListener("input", () => updateVotes(parseFloat(slider.value)));
    document.querySelectorAll(".preset-btn").forEach((b) => {{
      b.addEventListener("click", () => {{
        const y = parseFloat(b.dataset.years);
        slider.value = y;
        updateVotes(y);
      }});
    }});
    updateVotes(parseFloat(slider.value));

    // Term limit simulator (Artigo 50.º, n.º 1, b))
    const pastRole = document.getElementById("pastRole");
    const targetOrgan = document.getElementById("targetOrgan");
    const termBox = document.getElementById("termBox");

    function updateTermLimit() {{
      const past = pastRole.value;
      const target = targetOrgan.value;
      const mapOrgan = {{ pres_dir: "dir", pres_mag: "mag", pres_cf: "cf", vp_dir: null }};
      const barredOrgan = mapOrgan[past];
      if (barredOrgan === null) {{
        termBox.className = "term-result term-allowed";
        termBox.innerHTML = "<strong>PERMITIDO (lacuna provada):</strong> O Artigo 50.º, n.º 1, b) só limita mandatos de <em>Presidentes</em>. Um Vice-Presidente pode recandidatar-se sem limite.";
      }} else if (barredOrgan === target) {{
        termBox.className = "term-result term-blocked";
        termBox.innerHTML = "<strong>IMPEDIDO:</strong> Após 3 mandatos consecutivos como Presidente deste órgão, o Artigo 50.º, n.º 1, b) impede qualquer candidatura ao mesmo órgão no 4.º mandato.";
      }} else {{
        termBox.className = "term-result term-allowed";
        termBox.innerHTML = "<strong>PERMITIDO (rotação entre órgãos):</strong> Porque o texto restringe o impedimento «apenas ao órgão em que exerceram o mandato», o Presidente pode rodar imediatamente para outro órgão social.";
      }}
    }}

    pastRole.addEventListener("change", updateTermLimit);
    targetOrgan.addEventListener("change", updateTermLimit);
    updateTermLimit();
  </script>
</body>
</html>
"""


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    parsed = json.loads(PARSED_PATH.read_text(encoding="utf-8"))
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(build_html(manifest, parsed), encoding="utf-8")
    print(f"Wrote {OUT_HTML.relative_to(ROOT)} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
