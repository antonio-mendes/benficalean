#!/usr/bin/env python3
"""Generate a clean, editorial SL Benfica-styled Portuguese HTML visualizer at docs/index.html."""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data" / "manifest.json"
PARSED_PATH = ROOT / "data" / "parsed.json"
CREST_SVG = ROOT / "docs" / "assets" / "slb-logo.svg"
OUT_HTML = ROOT / "docs" / "index.html"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def pt_int(n: int) -> str:
    return f"{n:,}".replace(",", "\u202f")


def load_crest_data_uri() -> str:
    raw = CREST_SVG.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def build_html(manifest: list[dict], parsed: dict) -> str:
    summary = parsed["summary"]
    by_status = summary["by_status"]
    provs = parsed["provisions"]
    refs = parsed["references"]
    crest_uri = load_crest_data_uri()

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
    total_anomalies = (
        by_status.get("missing_target", 0)
        + by_status.get("self_citation", 0)
        + summary["numbering_anomalies"]
        + 1  # formal 48h vs 24h norm conflict
    )

    findings = [
        {
            "num": "01",
            "category": "estatutos",
            "kind": "Numeração & Remissão Quebrada",
            "severity": "error",
            "citation": "Estatutos 2025 · Art. 67.º e Art. 69.º, n.º 3",
            "title": "O Artigo 67.º repete o número «1.» — e deixa a remissão do Artigo 69.º a apontar para o vazio",
            "body": (
                "No texto oficial do Artigo 67.º (Constituição da Direção), surgem dois parágrafos consecutivos "
                "numerados como «1.», seguidos de «2.». Por causa desse erro tipográfico, não existe n.º 3. "
                "Dois artigos à frente, o Artigo 69.º, n.º 3 remete para a «alínea a) do n.º 3 do artigo 67.º» "
                "para definir quem substitui o Presidente da Direção nas suas ausências — norma que, na versão "
                "impressa, ficou sob o n.º 2."
            ),
            "quote": (
                "«...sendo, nas suas faltas e impedimentos, substituído pelo Vice-Presidente, designado nos termos da "
                "<mark>alínea a) do n.º 3 do artigo 67.º</mark>» — Estatutos 2025, Artigo 69.º, n.º 3"
            ),
            "fix": "Renumerar o segundo «1.» do Artigo 67.º para «2.» e o atual «2.» para «3.».",
            "lean": "BenficaLean.Audit.Proofs.anomaly_N_001 · defect_R_0039 · defect_R_0039_target_absent",
        },
        {
            "num": "02",
            "category": "estatutos",
            "kind": "Autorreferência Errada",
            "severity": "error",
            "citation": "Estatutos 2025 · Art. 69.º, n.º 2",
            "title": "O Artigo 69.º cita-se a si próprio em vez do Artigo 70.º (Vinculação do Clube)",
            "body": (
                "O Artigo 69.º regula apenas o modo de funcionamento e deliberações da Direção. Ao salvaguardar "
                "quando o Clube fica validamente obrigado perante terceiros, o n.º 2 remete para o próprio "
                "«artigo 69.º» — quando o artigo sobre a vinculação do Sport Lisboa e Benfica é o artigo seguinte, "
                "o Artigo 70.º."
            ),
            "quote": (
                "«...sem prejuízo do Clube ficar validamente vinculado, nos termos do disposto no "
                "<mark>artigo 69.º</mark> destes Estatutos.» — Estatutos 2025, Artigo 69.º, n.º 2"
            ),
            "fix": "Substituir «artigo 69.º» por «artigo 70.º» (Vinculação do SPORT LISBOA E BENFICA).",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0037",
        },
        {
            "num": "03",
            "category": "eleitoral2025",
            "kind": "Conflito Normativo",
            "severity": "warn",
            "citation": "Estatutos 2025 (Art. 64.º, n.º 5) vs. Reg. Eleitoral 2025 (Art. 5.º, n.º 8)",
            "title": "Prazo para corrigir candidaturas: 48 horas nos Estatutos contra apenas 24 horas no Regulamento Eleitoral",
            "body": (
                "Os Estatutos de 2025 garantem às listas 48 horas para corrigir deficiências na apresentação das "
                "candidaturas. O Regulamento Eleitoral publicado a 3 de setembro de 2025 reduz esse prazo para metade "
                "(24 horas). Uma lista que corrija uma falha formal às 36 horas cumpre os Estatutos mas é excluída pelo "
                "Regulamento."
            ),
            "quote": (
                "Estatutos, Art. 64.º, n.º 5: «...prazo de <mark>quarenta e oito horas</mark> para a correção...»<br>"
                "Reg. Eleitoral 2025, Art. 5.º, n.º 8: «...a mesa concederá um prazo de <mark>24 horas</mark>...»"
            ),
            "fix": "Prevalecendo os Estatutos, o Regulamento Eleitoral deve repor o prazo de 48 horas.",
            "lean": "BenficaLean.Rules.Elections.cure_deadline_conflict (testemunha construtiva: 36 horas)",
        },
        {
            "num": "04",
            "category": "eleitoral2025",
            "kind": "Remissão Inexistente",
            "severity": "error",
            "citation": "Regulamento Eleitoral 2025 (03/09/2025) · Art. 5.º, n.º 4",
            "title": "O Regulamento Eleitoral invoca um «Artigo 47.º, n.º 4» dos Estatutos de 2025 que não existe",
            "body": (
                "Para fundamentar a exigência de subscrição por sócios que representem pelo menos 10 000 votos, "
                "o Regulamento Eleitoral de 2025 remete para o «artigo 47.º, n.º 4 dos Estatutos de 2025». "
                "Contudo, o Artigo 47.º (Órgãos sociais) só tem dois números (n.º 1 e n.º 2)."
            ),
            "quote": (
                "«Cada lista deve ser subscrita por sócios (...) representando na sua totalidade, pelo menos, "
                "10 000 votos, nos termos do <mark>artigo 47.º, n.º 4</mark> dos Estatutos de 2025.»"
            ),
            "fix": "Corrigir a remissão para o Artigo 64.º, n.º 7 dos Estatutos de 2025.",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0056 · defect_R_0056_target_absent",
        },
        {
            "num": "05",
            "category": "repub2021",
            "kind": "Publicação Desatualizada (5 erros)",
            "severity": "muted",
            "citation": "slbenfica.pt (02/10/2025) · Artigos 5.º, 6.º, 31.º e 35.º",
            "title": "A página de 2 de outubro de 2025 para as eleições de 25 de outubro republicou o regulamento de 2021",
            "body": (
                "Uma publicação oficial de 02/10/2025 dedicada às eleições de 25 de outubro de 2025 contém no corpo "
                "o texto antigo de 2021 (chegando a referir «9 de outubro de 2021»). Face aos Estatutos de 2025, "
                "quebram 4 remissões (Artigos 29.º, 54.º n.º 1 c) e 55.º n.º 2 a)). O próprio texto de 2021 tem ainda "
                "um defeito interno no Artigo 31.º, alínea c), que cita «o número anterior» num artigo sem números."
            ),
            "quote": (
                "Preâmbulo: «...visa regular as próximas eleições (...) a realizar no dia <mark>9 de outubro de 2021</mark>...»<br>"
                "Art. 31.º, c): «...terminado o apuramento dos votos como previsto <mark>no número anterior</mark>...»"
            ),
            "fix": "Substituir ou sinalizar a página de 02/10/2025, remetendo os sócios para o Regulamento Eleitoral de 2025.",
            "lean": "BenficaLean.Audit.Proofs.defect_R_0069 · R_0074 · R_0075 · R_0092 · R_0094",
        },
        {
            "num": "06",
            "category": "lacunas",
            "kind": "Lacunas Estruturais Provadas",
            "severity": "warn",
            "citation": "Estatutos 2025 · Art. 50.º, n.º 1, b) e Art. 64.º, n.º 2–3",
            "title": "Rotação de Presidentes entre órgãos, Vice-Presidentes sem limite e empate 50–50 sem desempate",
            "body": (
                "A formalização matemática das regras comprovou três casos-limite que o texto atual deixa em aberto: "
                "(1) após 3 mandatos seguidos como Presidente da Direção, a restrição aplica-se apenas «ao órgão em que "
                "exerceram o mandato», permitindo candidatura imediata à Presidência da Mesa da AG, Conselho Fiscal ou "
                "Comissão de Remunerações; (2) o limite abrange apenas Presidentes, deixando Vice-Presidentes sem teto; "
                "(3) num empate exato 50%–50% na 2.ª volta, o Artigo 64.º não define critério de desempate."
            ),
            "quote": (
                "Art. 50.º, n.º 1, b): «...sendo que o impedimento <mark>apenas abrange candidaturas ao órgão em que "
                "exerceram o mandato</mark>.»"
            ),
            "fix": "Pontos de desenho estatutário a clarificar numa futura revisão ou em sede regulamentar.",
            "lean": "Governance.three_term_direcao_president_may_run_for_mag · three_term_vp_not_barred · Elections.round2_exact_tie_has_no_absolute_majority",
        },
    ]

    findings_markup = []
    for f in findings:
        dot_cls = {"error": "dot-red", "warn": "dot-gold", "muted": "dot-muted"}[f["severity"]]
        findings_markup.append(
            f"""
        <article class="finding" data-category="{esc(f['category'])}">
          <div class="finding-rail">
            <span class="finding-num">{f['num']}</span>
          </div>
          <div class="finding-main">
            <div class="finding-kicker">
              <span class="status-dot {dot_cls}"></span>
              <span class="finding-kind">{esc(f['kind'])}</span>
              <span class="sep">·</span>
              <span class="finding-cit">{esc(f['citation'])}</span>
            </div>
            <h3>{esc(f['title'])}</h3>
            <p class="finding-body">{esc(f['body'])}</p>
            <blockquote class="excerpt">{f['quote']}</blockquote>
            <p class="finding-fix"><strong>Correção sugerida:</strong> {esc(f['fix'])}</p>
            <details class="proof-details">
              <summary>Ver prova técnica (Lean 4)</summary>
              <code>{esc(f['lean'])}</code>
            </details>
          </div>
        </article>"""
        )

    table_rows = []
    for ds in doc_stats:
        pct = max(4, round((ds["provisions"] / max_provs) * 100))
        if ds["defects"] == 0 and not ds["has_conflict"]:
            status_html = '<span class="st-ok"><span class="status-dot dot-green"></span>0 erros</span>'
            bar_cls = "fill-sad"
        elif ds["has_conflict"]:
            status_html = f'<span class="st-warn"><span class="status-dot dot-gold"></span>{ds["defects"]} erro + 1 conflito</span>'
            bar_cls = "fill-warn"
        else:
            lbl = "erro" if ds["defects"] == 1 else "erros"
            status_html = f'<span class="st-err"><span class="status-dot dot-red"></span>{ds["defects"]} {lbl}</span>'
            bar_cls = "fill-red"

        table_rows.append(
            f"""
          <tr>
            <td class="col-doc">
              <span class="entity-label entity-{ds['entity'].lower()}">{esc(ds['entity'])}</span>
              <a href="{esc(ds['url'])}" target="_blank" rel="noopener noreferrer">{esc(ds['title'])}</a>
              <div class="mini-bar"><span class="{bar_cls}" style="width:{pct}%"></span></div>
            </td>
            <td class="num">{ds['articles']}</td>
            <td class="num">{pt_int(ds['provisions'])}</td>
            <td class="num">{ds['refs']}</td>
            <td class="col-status">{status_html}</td>
          </tr>"""
        )

    return f"""<!DOCTYPE html>
<html lang="pt-PT">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>benficalean — Auditoria Formal aos Estatutos e Regulamentos do SL Benfica</title>
  <style>
    :root {{
      --slb-red: #E30613;
      --slb-red-ink: color-mix(in srgb, #E30613 84%, var(--foreground, #161414) 16%);
      --slb-gold: color-mix(in srgb, #C4972F 85%, var(--foreground, #161414) 15%);
      --ink: var(--foreground, #161414);
      --ink-2: var(--muted-foreground, #5A5452);
      --line: var(--border, #E3DCD8);
      --surface: var(--card, #F7F4F1);
      --surface-alt: var(--secondary, #F0ECE8);
      --ok: var(--success, #1A7F37);
      --font-serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
      --font-sans: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif);
      --font-mono: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace);
    }}

    * {{ box-sizing: border-box; }}

    html, body {{
      margin: 0;
      padding: 0;
      font-family: var(--font-sans);
      color: var(--ink);
      line-height: 1.58;
      -webkit-font-smoothing: antialiased;
    }}

    @media (prefers-color-scheme: dark) {{
      :root {{
        --ink: var(--foreground, #F3F0EE);
        --ink-2: var(--muted-foreground, #A8A09C);
        --line: var(--border, #2C2726);
        --surface: var(--card, #1A1716);
        --surface-alt: var(--secondary, #231F1E);
        --ok: var(--success, #3FB950);
      }}
      body {{ background: var(--background, #0E0C0C); }}
    }}

    @media (prefers-color-scheme: light) {{
      body {{ background: var(--background, #FAF9F7); }}
    }}

    .wrap {{
      max-width: 920px;
      margin: 0 auto;
      padding: 20px 20px 44px;
    }}

    /* ===== MASTHEAD ===== */
    .masthead {{
      border-top: 3px solid var(--slb-red);
      padding-top: 18px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--line);
    }}

    .masthead-row {{
      display: flex;
      align-items: center;
      gap: 18px;
    }}

    .crest {{
      width: 68px;
      height: auto;
      flex-shrink: 0;
      display: block;
    }}

    .masthead-copy {{
      min-width: 0;
      flex: 1;
    }}

    .eyebrow {{
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.13em;
      text-transform: uppercase;
      color: var(--slb-red-ink);
      margin-bottom: 4px;
    }}

    .masthead h1 {{
      margin: 0;
      font-family: var(--font-serif);
      font-size: clamp(24px, 3.8vw, 34px);
      font-weight: 700;
      line-height: 1.12;
      letter-spacing: -0.015em;
      color: var(--ink);
    }}

    .dek {{
      margin: 6px 0 0;
      font-size: 14.5px;
      color: var(--ink-2);
      max-width: 680px;
    }}

    /* ===== METRICS STRIP ===== */
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      border-bottom: 1px solid var(--line);
    }}

    .metric {{
      padding: 14px 12px 14px 0;
      border-right: 1px solid var(--line);
    }}

    .metric:not(:first-child) {{
      padding-left: 14px;
    }}

    .metric:last-child {{
      border-right: none;
      padding-right: 0;
    }}

    .metric-val {{
      font-family: var(--font-serif);
      font-size: 25px;
      font-weight: 700;
      line-height: 1.1;
      font-variant-numeric: tabular-nums;
      color: var(--ink);
    }}

    .metric-val.accent {{
      color: var(--slb-red-ink);
    }}

    .metric-lbl {{
      margin-top: 3px;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--ink);
    }}

    .metric-sub {{
      font-size: 11px;
      color: var(--ink-2);
      margin-top: 1px;
    }}

    /* ===== EDITORIAL INTRO ===== */
    .intro-grid {{
      display: grid;
      grid-template-columns: 1.35fr 1fr;
      gap: 24px;
      padding: 20px 0;
      border-bottom: 1px solid var(--line);
    }}

    .intro-grid h2 {{
      margin: 0 0 8px;
      font-family: var(--font-serif);
      font-size: 17px;
      font-weight: 700;
      color: var(--ink);
    }}

    .intro-grid p {{
      margin: 0 0 8px;
      font-size: 13.5px;
      color: var(--ink-2);
    }}

    .intro-grid p:last-child {{ margin-bottom: 0; }}

    .takeaway {{
      border-left: 2px solid var(--slb-red);
      padding-left: 16px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 10px;
    }}

    .takeaway-item {{
      font-size: 13px;
      color: var(--ink-2);
    }}

    .takeaway-item strong {{
      display: block;
      font-size: 13.5px;
      color: var(--ink);
      margin-bottom: 1px;
    }}

    /* ===== SECTION HEADINGS ===== */
    .sec {{
      padding-top: 24px;
      padding-bottom: 24px;
      border-bottom: 1px solid var(--line);
    }}

    .sec-head {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}

    .sec-head h2 {{
      margin: 0;
      font-family: var(--font-serif);
      font-size: 20px;
      font-weight: 700;
      color: var(--ink);
    }}

    .sec-note {{
      font-size: 12px;
      color: var(--ink-2);
    }}

    /* ===== UNDERLINE TABS ===== */
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 18px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 4px;
    }}

    .tab-btn {{
      appearance: none;
      background: transparent;
      border: none;
      border-bottom: 2px solid transparent;
      margin-bottom: -1px;
      padding: 8px 0;
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      color: var(--ink-2);
      cursor: pointer;
      transition: color 0.15s ease, border-color 0.15s ease;
    }}

    .tab-btn:hover {{
      color: var(--ink);
    }}

    .tab-btn.active {{
      color: var(--slb-red-ink);
      border-bottom-color: var(--slb-red);
    }}

    /* ===== FINDINGS LIST ===== */
    .finding {{
      display: grid;
      grid-template-columns: 36px minmax(0, 1fr);
      gap: 14px;
      padding: 18px 0;
      border-bottom: 1px solid var(--line);
    }}

    .finding:last-child {{
      border-bottom: none;
      padding-bottom: 0;
    }}

    .finding.hidden {{ display: none; }}

    .finding-num {{
      font-family: var(--font-serif);
      font-size: 20px;
      font-weight: 700;
      color: var(--slb-red-ink);
      line-height: 1.15;
      font-variant-numeric: tabular-nums;
    }}

    .finding-kicker {{
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 11.5px;
      margin-bottom: 5px;
    }}

    .status-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      display: inline-block;
      flex-shrink: 0;
    }}

    .dot-red {{ background: var(--slb-red); }}
    .dot-gold {{ background: var(--slb-gold); }}
    .dot-green {{ background: var(--ok); }}
    .dot-muted {{ background: var(--ink-2); }}

    .finding-kind {{
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--ink);
    }}

    .sep {{ color: var(--ink-2); }}

    .finding-cit {{
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--ink-2);
    }}

    .finding h3 {{
      margin: 0 0 7px;
      font-family: var(--font-serif);
      font-size: 16.5px;
      font-weight: 700;
      line-height: 1.3;
      color: var(--ink);
    }}

    .finding-body {{
      margin: 0 0 11px;
      font-size: 13.5px;
      color: var(--ink-2);
    }}

    .excerpt {{
      margin: 0 0 10px;
      padding: 8px 0 8px 14px;
      border-left: 2px solid var(--slb-red);
      font-family: var(--font-serif);
      font-style: italic;
      font-size: 13.2px;
      line-height: 1.5;
      color: var(--ink);
    }}

    .excerpt mark {{
      background: rgba(227, 6, 19, 0.14);
      color: inherit;
      padding: 1px 3px;
      border-radius: 2px;
      font-style: normal;
      font-weight: 600;
    }}

    .finding-fix {{
      margin: 0;
      font-size: 13px;
      color: var(--ink);
    }}

    .proof-details {{
      margin-top: 8px;
      font-size: 11.5px;
      color: var(--ink-2);
    }}

    .proof-details summary {{
      cursor: pointer;
      user-select: none;
      display: inline-block;
      font-weight: 600;
    }}

    .proof-details summary:hover {{
      color: var(--slb-red);
    }}

    .proof-details code {{
      display: block;
      margin-top: 5px;
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 6px 9px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius, 4px);
      color: var(--ink);
      word-break: break-all;
    }}

    /* ===== CORPUS TABLE ===== */
    .table-wrap {{
      width: 100%;
      overflow-x: auto;
    }}

    table.corpus {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
      font-variant-numeric: tabular-nums;
    }}

    table.corpus th {{
      text-align: left;
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--ink-2);
      padding: 8px 6px 8px 0;
      border-bottom: 2px solid var(--ink);
    }}

    table.corpus th.num,
    table.corpus td.num {{
      text-align: right;
      white-space: nowrap;
      padding-left: 6px;
      padding-right: 6px;
    }}

    table.corpus td {{
      padding: 10px 6px 10px 0;
      border-bottom: 1px solid var(--line);
      vertical-align: middle;
    }}

    table.corpus tr:last-child td {{
      border-bottom: none;
    }}

    .col-doc a {{
      color: var(--ink);
      text-decoration: none;
      font-weight: 500;
    }}

    .col-doc a:hover {{
      color: var(--slb-red);
      text-decoration: underline;
    }}

    .entity-label {{
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 0.07em;
      text-transform: uppercase;
      margin-right: 7px;
      vertical-align: 1px;
    }}

    .entity-clube {{ color: var(--slb-red-ink); }}
    .entity-sad {{ color: var(--slb-gold); }}

    .mini-bar {{
      margin-top: 5px;
      height: 3px;
      width: 100%;
      max-width: 240px;
      background: var(--line);
    }}

    .mini-bar span {{
      display: block;
      height: 100%;
    }}

    .fill-red {{ background: var(--slb-red); }}
    .fill-warn {{ background: var(--slb-gold); }}
    .fill-sad {{ background: var(--ink-2); opacity: 0.55; }}

    .col-status {{
      white-space: nowrap;
      text-align: right;
      padding-right: 0 !important;
      font-size: 12px;
      font-weight: 600;
    }}

    .col-status .status-dot {{ margin-right: 6px; }}
    .st-ok {{ color: var(--ok); }}
    .st-warn {{ color: var(--slb-gold); }}
    .st-err {{ color: var(--slb-red-ink); }}

    /* ===== INTERACTIVE SIMULATOR ===== */
    .sim-shell {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius, 6px);
      padding: 16px;
    }}

    .sim-panel {{ display: none; padding-top: 14px; }}
    .sim-panel.active {{ display: block; }}

    .sim-row {{
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 20px;
      align-items: start;
    }}

    .control-label {{
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink);
      display: flex;
      justify-content: space-between;
      margin-bottom: 6px;
    }}

    input[type="range"] {{
      width: 100%;
      accent-color: var(--slb-red);
      cursor: pointer;
    }}

    .presets {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 10px;
    }}

    .preset {{
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 600;
      padding: 4px 8px;
      background: transparent;
      border: 1px solid var(--line);
      border-radius: 3px;
      color: var(--ink-2);
      cursor: pointer;
    }}

    .preset:hover {{
      border-color: var(--slb-red);
      color: var(--slb-red);
    }}

    .sim-out {{
      border-left: 2px solid var(--slb-red);
      padding-left: 14px;
    }}

    .sim-big {{
      font-family: var(--font-serif);
      font-size: 28px;
      font-weight: 700;
      line-height: 1.1;
      color: var(--ink);
    }}

    .sim-explain {{
      margin: 6px 0 0;
      font-size: 13px;
      color: var(--ink-2);
    }}

    .tier-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
      margin-top: 12px;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}

    .tier {{
      font-size: 11px;
      color: var(--ink-2);
      padding: 5px 6px;
      border-top: 2px solid transparent;
    }}

    .tier strong {{
      display: block;
      font-size: 13px;
      color: var(--ink);
      font-variant-numeric: tabular-nums;
    }}

    .tier.active {{
      border-top-color: var(--slb-red);
    }}

    .tier.active strong {{
      color: var(--slb-red);
    }}

    .field {{
      margin-bottom: 10px;
    }}

    .field label {{
      display: block;
      font-size: 12px;
      font-weight: 600;
      color: var(--ink);
      margin-bottom: 4px;
    }}

    .field select {{
      width: 100%;
      font-family: var(--font-sans);
      font-size: 13px;
      padding: 7px 9px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--background, #FFFFFF);
      color: var(--ink);
    }}

    .verdict-title {{
      font-family: var(--font-serif);
      font-size: 18px;
      font-weight: 700;
      margin-bottom: 4px;
    }}

    .verdict-blocked {{ color: var(--slb-red); }}
    .verdict-allowed {{ color: var(--slb-gold); }}

    /* ===== PROVED RULES SUMMARY ===== */
    .rules-list {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px 24px;
      margin-top: 18px;
    }}

    .rule-item {{
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}

    .rule-item h4 {{
      margin: 0 0 4px;
      font-size: 13.5px;
      font-weight: 700;
      color: var(--ink);
    }}

    .rule-item h4 span {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--slb-red);
      margin-left: 6px;
    }}

    .rule-item p {{
      margin: 0;
      font-size: 12.8px;
      color: var(--ink-2);
    }}

    /* ===== COLOPHON ===== */
    .colophon {{
      padding-top: 16px;
      font-size: 12px;
      color: var(--ink-2);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }}

    .colophon a {{
      color: var(--ink);
      text-decoration: underline;
      text-decoration-color: var(--slb-red);
      text-underline-offset: 2px;
    }}

    @media (max-width: 640px) {{
      .masthead-row {{ align-items: flex-start; gap: 12px; }}
      .crest {{ width: 52px; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .metric {{ border-right: none; padding: 10px 0 !important; border-bottom: 1px solid var(--line); }}
      .intro-grid {{ grid-template-columns: 1fr; gap: 16px; }}
      .finding {{ grid-template-columns: 1fr; gap: 4px; }}
      .sim-row {{ grid-template-columns: 1fr; }}
      .rules-list {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <!-- MASTHEAD -->
    <header class="masthead">
      <div class="masthead-row">
        <img class="crest" src="{crest_uri}" alt="Emblema do Sport Lisboa e Benfica" />
        <div class="masthead-copy">
          <div class="eyebrow">Sport Lisboa e Benfica · Auditoria Formal Independente</div>
          <h1>benficalean</h1>
          <p class="dek">
            Análise exaustiva aos Estatutos e Regulamentos oficiais do Clube e da Futebol, SAD —
            com cada remissão quebrada, conflito de prazos e lacuna nas regras verificada matematicamente.
          </p>
        </div>
      </div>
    </header>

    <!-- METRICS STRIP -->
    <div class="metrics" role="region" aria-label="Resumo quantitativo">
      <div class="metric">
        <div class="metric-val">{summary['documents']}</div>
        <div class="metric-lbl">Documentos oficiais</div>
        <div class="metric-sub">3 do Clube · 6 da SAD</div>
      </div>
      <div class="metric">
        <div class="metric-val">{pt_int(summary['provisions'])}</div>
        <div class="metric-lbl">Disposições indexadas</div>
        <div class="metric-sub">{total_articles} artigos, n.ºs e alíneas</div>
      </div>
      <div class="metric">
        <div class="metric-val">{total_valid} / {total_refs}</div>
        <div class="metric-lbl">Remissões válidas</div>
        <div class="metric-sub">0 erros nos 6 docs da SAD</div>
      </div>
      <div class="metric">
        <div class="metric-val accent">{total_anomalies}</div>
        <div class="metric-lbl">Anomalias verificadas</div>
        <div class="metric-sub">8 remissões · 1 numeração · 1 conflito</div>
      </div>
    </div>

    <!-- PLAIN-LANGUAGE NOTE -->
    <div class="intro-grid">
      <div>
        <h2>O que é esta análise?</h2>
        <p>
          Os regulamentos de um clube funcionam como um mapa: um artigo remete para outro
          (<em>«nos termos da alínea a) do n.º 3 do artigo 67.º»</em>) e fixa regras numéricas de votos, prazos e mandatos.
          Após uma revisão estatutária profunda como a de 2025, é fácil ficarem pontas soltas.
        </p>
        <p>
          Descarregámos os 9 documentos públicos de <strong>slbenfica.pt</strong> e submetemos todas as ligações e regras
          ao <strong>Lean 4</strong> — um verificador matemático que valida cada conclusão sem margem para erro de leitura humana.
        </p>
      </div>
      <div class="takeaway">
        <div class="takeaway-item">
          <strong>Clube (Estatutos &amp; Reg. Eleitoral 2025)</strong>
          3 defeitos de texto/remissão, 1 conflito direto de prazos (48h vs. 24h) e 1 página oficial de outubro de 2025 ainda com o regulamento de 2021.
        </div>
        <div class="takeaway-item">
          <strong>Benfica SAD (6 documentos)</strong>
          Limpeza estrutural total: 0 remissões quebradas nos Estatutos da SAD e nos 5 regulamentos internos (incluindo o de junho de 2026).
        </div>
      </div>
    </div>

    <!-- FINDINGS -->
    <section class="sec">
      <div class="sec-head">
        <h2>Principais descobertas</h2>
        <span class="sec-note">Todas comprovadas sem exceção pelo verificador matemático</span>
      </div>

      <div class="tabs" role="tablist" aria-label="Filtrar descobertas">
        <button class="tab-btn active" data-filter="all">Todas (6)</button>
        <button class="tab-btn" data-filter="estatutos">Estatutos 2025 (2)</button>
        <button class="tab-btn" data-filter="eleitoral2025">Reg. Eleitoral 2025 (2)</button>
        <button class="tab-btn" data-filter="repub2021">Republicação 2021 (1)</button>
        <button class="tab-btn" data-filter="lacunas">Lacunas (1)</button>
      </div>

      <div>
        {"".join(findings_markup)}
      </div>
    </section>

    <!-- CORPUS TABLE -->
    <section class="sec">
      <div class="sec-head">
        <h2>Os 9 documentos analisados</h2>
        <span class="sec-note">Fontes oficiais em slbenfica.pt</span>
      </div>
      <div class="table-wrap">
        <table class="corpus">
          <thead>
            <tr>
              <th>Documento</th>
              <th class="num">Artigos</th>
              <th class="num">Disposições</th>
              <th class="num">Remissões</th>
              <th class="num" style="padding-right:0">Estado</th>
            </tr>
          </thead>
          <tbody>
            {"".join(table_rows)}
          </tbody>
        </table>
      </div>
    </section>

    <!-- INTERACTIVE SIMULATOR -->
    <section class="sec">
      <div class="sec-head">
        <h2>Testar as regras dos Estatutos 2025</h2>
        <span class="sec-note">Simulação direta das normas formalizadas</span>
      </div>

      <div class="sim-shell">
        <div class="tabs" role="tablist" aria-label="Escolher simulador">
          <button class="tab-btn active" data-sim="votes">Calculadora de Votos · Art. 25.º</button>
          <button class="tab-btn" data-sim="terms">Limite de Mandatos · Art. 50.º, n.º 1, b)</button>
        </div>

        <div id="sim-votes" class="sim-panel active">
          <div class="sim-row">
            <div>
              <div class="control-label">
                <span>Antiguidade de sócio (quotas em dia)</span>
                <span id="yearsLabel">1,0 anos</span>
              </div>
              <input id="yearsSlider" type="range" min="0" max="40" step="0.5" value="1" aria-label="Anos de filiação" />
              <div class="presets">
                <button class="preset" data-years="1">1 ano exato</button>
                <button class="preset" data-years="3">3 anos</button>
                <button class="preset" data-years="8">8 anos</button>
                <button class="preset" data-years="15">15 anos</button>
                <button class="preset" data-years="26">26 anos</button>
              </div>
              <div class="tier-strip">
                <div class="tier" id="tierA"><strong>3 votos</strong>1–5 anos</div>
                <div class="tier" id="tierB"><strong>10 votos</strong>5–10 anos</div>
                <div class="tier" id="tierC"><strong>20 votos</strong>10–25 anos</div>
                <div class="tier" id="tierD"><strong>50 votos</strong>+25 anos</div>
              </div>
            </div>
            <div class="sim-out">
              <div class="sim-big" id="voteValue">0 votos</div>
              <p class="sim-explain" id="voteExplain"></p>
            </div>
          </div>
        </div>

        <div id="sim-terms" class="sim-panel">
          <div class="sim-row">
            <div>
              <div class="field">
                <label for="pastRole">Cargo exercido nos últimos 3 mandatos seguidos (12 anos)</label>
                <select id="pastRole">
                  <option value="pres_dir">Presidente da Direção</option>
                  <option value="pres_mag">Presidente da Mesa da Assembleia Geral</option>
                  <option value="pres_cf">Presidente do Conselho Fiscal</option>
                  <option value="vp_dir">Vice-Presidente da Direção</option>
                </select>
              </div>
              <div class="field" style="margin-bottom:0">
                <label for="targetOrgan">Órgão a que se candidata no 4.º mandato</label>
                <select id="targetOrgan">
                  <option value="dir">Direção</option>
                  <option value="mag" selected>Mesa da Assembleia Geral</option>
                  <option value="cf">Conselho Fiscal</option>
                  <option value="cr">Comissão de Remunerações</option>
                </select>
              </div>
            </div>
            <div class="sim-out" id="termOut"></div>
          </div>
        </div>
      </div>

      <div class="rules-list">
        <div class="rule-item">
          <h4>Voto eletrónico exige unanimidade <span>Art. 48.º</span></h4>
          <p>O voto presencial em urna é obrigatório. Basta <strong>uma única lista concorrente</strong> opor-se para que o voto eletrónico fique interdito.</p>
        </div>
        <div class="rule-item">
          <h4>Empate 50–50 na 2.ª volta sem desempate <span>Art. 64.º</span></h4>
          <p>Na 1.ª volta exige-se maioria absoluta estrita (no máximo um vencedor). Num empate exato na 2.ª volta, o texto não prevê regra de desempate.</p>
        </div>
        <div class="rule-item">
          <h4>Teto de 0,5% e não-acumulação com a SAD <span>Art. 68.º</span></h4>
          <p>A remuneração total da Direção não pode ultrapassar 0,5% da faturação consolidada das participadas, nem acumular com cargos remunerados na SAD.</p>
        </div>
        <div class="rule-item">
          <h4>Controlo da SAD e revisões estatutárias <span>Art. 6.º · 88.º–89.º</span></h4>
          <p>O Clube detém obrigatoriamente mais de 50% do capital e votos da SAD. Revisões exigem 8 anos (ou quórum de 50% dos sócios), 60 dias de aviso e maioria de 3/4.</p>
        </div>
      </div>
    </section>

    <footer class="colophon">
      <div>Projeto independente — não oficial, não constitui aconselhamento jurídico · Inspirado em <a href="https://github.com/microchipgnu/portugalean" target="_blank" rel="noopener noreferrer">portugalean</a></div>
      <div><a href="https://github.com/antonio-mendes/benficalean" target="_blank" rel="noopener noreferrer">github.com/antonio-mendes/benficalean</a></div>
    </footer>
  </div>

  <script>
    // Filter findings
    const fTabs = document.querySelectorAll('[data-filter]');
    const fItems = document.querySelectorAll('.finding');
    fTabs.forEach((btn) => {{
      btn.addEventListener('click', () => {{
        fTabs.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const cat = btn.dataset.filter;
        fItems.forEach((el) => el.classList.toggle('hidden', cat !== 'all' && el.dataset.category !== cat));
      }});
    }});

    // Switch simulator tabs
    const sTabs = document.querySelectorAll('[data-sim]');
    const sPanels = document.querySelectorAll('.sim-panel');
    sTabs.forEach((btn) => {{
      btn.addEventListener('click', () => {{
        sTabs.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        sPanels.forEach((p) => p.classList.toggle('active', p.id === 'sim-' + btn.dataset.sim));
      }});
    }});

    // Voting calculator (Artigo 25.º)
    const slider = document.getElementById('yearsSlider');
    const yearsLabel = document.getElementById('yearsLabel');
    const voteValue = document.getElementById('voteValue');
    const voteExplain = document.getElementById('voteExplain');
    const tiers = {{
      A: document.getElementById('tierA'),
      B: document.getElementById('tierB'),
      C: document.getElementById('tierC'),
      D: document.getElementById('tierD'),
    }};

    function updateVotes(y) {{
      yearsLabel.textContent = y.toFixed(1).replace('.', ',') + ' anos';
      Object.values(tiers).forEach((el) => el.classList.remove('active'));
      let votes = 0;
      let msg = '';
      if (y <= 1) {{
        votes = 0;
        msg = y === 1
          ? 'Caso-limite verificado: com exatamente 1 ano (365 dias) o sócio tem <strong>0 votos</strong> porque o Artigo 25.º exige «mais de um ano» (estrito).'
          : 'Com menos de 1 ano de filiação, o sócio ainda não tem direito de voto (<strong>0 votos</strong>).';
      }} else if (y <= 5) {{
        votes = 3;
        tiers.A.classList.add('active');
        msg = 'Escalão a) — mais de 1 até 5 anos. São precisos <strong>3\u202f334 sócios</strong> deste escalão para reunir 10\u202f000 votos.';
      }} else if (y <= 10) {{
        votes = 10;
        tiers.B.classList.add('active');
        msg = 'Escalão b) — mais de 5 até 10 anos. São precisos <strong>1\u202f000 sócios</strong> deste escalão para reunir 10\u202f000 votos.';
      }} else if (y <= 25) {{
        votes = 20;
        tiers.C.classList.add('active');
        msg = 'Escalão c) — mais de 10 até 25 anos. São precisos <strong>500 sócios</strong> deste escalão para reunir 10\u202f000 votos.';
      }} else {{
        votes = 50;
        tiers.D.classList.add('active');
        msg = 'Escalão d) — mais de 25 anos. Bastam <strong>200 sócios</strong> deste escalão para atingir o limiar de 10\u202f000 votos.';
      }}
      voteValue.textContent = votes + (votes === 1 ? ' voto' : ' votos');
      voteExplain.innerHTML = msg;
    }}

    slider.addEventListener('input', () => updateVotes(parseFloat(slider.value)));
    document.querySelectorAll('.preset').forEach((b) => {{
      b.addEventListener('click', () => {{
        const y = parseFloat(b.dataset.years);
        slider.value = y;
        updateVotes(y);
      }});
    }});
    updateVotes(parseFloat(slider.value));

    // Term limit tester (Artigo 50.º, n.º 1, b))
    const pastRole = document.getElementById('pastRole');
    const targetOrgan = document.getElementById('targetOrgan');
    const termOut = document.getElementById('termOut');

    function updateTerms() {{
      const map = {{ pres_dir: 'dir', pres_mag: 'mag', pres_cf: 'cf', vp_dir: null }};
      const barred = map[pastRole.value];
      const target = targetOrgan.value;
      if (barred === null) {{
        termOut.innerHTML =
          '<div class="verdict-title verdict-allowed">Permitido</div>' +
          '<p class="sim-explain">O Artigo 50.º, n.º 1, b) aplica-se apenas a <em>Presidentes</em>. Um Vice-Presidente pode recandidatar-se sem limite de mandatos.</p>';
      }} else if (barred === target) {{
        termOut.innerHTML =
          '<div class="verdict-title verdict-blocked">Impedido</div>' +
          '<p class="sim-explain">Após 3 mandatos consecutivos como Presidente deste órgão, não pode candidatar-se ao mesmo órgão no 4.º mandato.</p>';
      }} else {{
        termOut.innerHTML =
          '<div class="verdict-title verdict-allowed">Permitido (rotação)</div>' +
          '<p class="sim-explain">Como o texto limita o impedimento «apenas ao órgão em que exerceram o mandato», pode candidatar-se de imediato a outro órgão social.</p>';
      }}
    }}

    pastRole.addEventListener('change', updateTerms);
    targetOrgan.addEventListener('change', updateTerms);
    updateTerms();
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
