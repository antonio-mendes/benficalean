#!/usr/bin/env python3
"""Parse SL Benfica Clube + SAD regulatory texts into provisions, audit cross-references,
and emit Lean 4 structural proof modules + Markdown audit report.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data" / "manifest.json"

ART_HEADER_RE = re.compile(
    r"^(?:Artigo|ARTIGO)\s+(\d+)\s*[º°\.]*(?:\s*-\s*([A-Z]))?[\.º°]*\s*$"
)
NUM_RE = re.compile(r"^(\d{1,2})\s*(?:\.|–|-|\))\s+(.+)$")
ALINEA_RE = re.compile(r"^([a-z]{1,2})\)\s+(.+)$")
SECTION_RE = re.compile(
    r"^(?:CAP[ÍI]TULO|Cap[íi]tulo|SEC[ÇC][ÃA]O|Sec[çc][ãa]o|SUBSEC[ÇC][ÃA]O|T[ÍI]TULO|T[íi]tulo|PARTE|ANEXO|Anexo)\b"
)


def norm_art_id(num: str, suffix: Optional[str] = None) -> str:
    n = str(int(num))
    return f"{n}-{suffix.upper()}" if suffix else n


@dataclass
class Provision:
    id: str
    doc_id: str
    article: str
    numero: Optional[str]
    alinea: Optional[str]
    title: str
    text: str


@dataclass
class NumberingAnomaly:
    id: str
    doc_id: str
    article: str
    expected: int
    found: int
    line: str


def parse_document(doc_id: str, raw_text: str) -> tuple[list[Provision], list[NumberingAnomaly]]:
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in raw_text.splitlines()]
    articles: list[tuple[str, str, list[str]]] = []
    cur_art: Optional[str] = None
    cur_title: str = ""
    cur_lines: list[str] = []
    expect_title = False

    for line in lines:
        if not line:
            continue
        m = ART_HEADER_RE.match(line)
        if m:
            if cur_art is not None:
                articles.append((cur_art, cur_title, cur_lines))
            cur_art = norm_art_id(m.group(1), m.group(2))
            cur_title = ""
            cur_lines = []
            expect_title = True
            continue

        if cur_art is None:
            continue

        if SECTION_RE.match(line):
            articles.append((cur_art, cur_title, cur_lines))
            cur_art = None
            cur_title = ""
            cur_lines = []
            expect_title = False
            continue

        if expect_title:
            if NUM_RE.match(line) or ALINEA_RE.match(line) or len(line) > 120:
                expect_title = False
                cur_lines.append(line)
            else:
                cur_title = line.strip("()")
                expect_title = False
            continue

        cur_lines.append(line)

    if cur_art is not None:
        articles.append((cur_art, cur_title, cur_lines))

    provisions: list[Provision] = []
    anomalies: list[NumberingAnomaly] = []
    seen_ids: set[str] = set()

    def add_prov(p: Provision) -> None:
        if p.id not in seen_ids:
            seen_ids.add(p.id)
            provisions.append(p)

    for art_key, art_title, body_lines in articles:
        art_pid = f"{doc_id}:art{art_key}"
        add_prov(Provision(art_pid, doc_id, art_key, None, None, art_title, "\n".join(body_lines)))

        cur_num: Optional[str] = None
        cur_num_lines: list[str] = []
        cur_al: Optional[str] = None
        cur_al_lines: list[str] = []
        last_num_int = 0

        def flush_al() -> None:
            nonlocal cur_al, cur_al_lines
            if cur_al is not None:
                pid = (
                    f"{doc_id}:art{art_key}:n{cur_num}:{cur_al}"
                    if cur_num is not None
                    else f"{doc_id}:art{art_key}:{cur_al}"
                )
                add_prov(Provision(pid, doc_id, art_key, cur_num, cur_al, art_title, " ".join(cur_al_lines)))
                cur_al = None
                cur_al_lines = []

        def flush_num() -> None:
            nonlocal cur_num, cur_num_lines
            flush_al()
            if cur_num is not None:
                pid = f"{doc_id}:art{art_key}:n{cur_num}"
                add_prov(Provision(pid, doc_id, art_key, cur_num, None, art_title, " ".join(cur_num_lines)))
                cur_num = None
                cur_num_lines = []

        for line in body_lines:
            nm = NUM_RE.match(line)
            if nm:
                n_val = int(nm.group(1))
                if n_val <= 20:
                    if last_num_int > 0 and n_val != last_num_int + 1:
                        anomalies.append(
                            NumberingAnomaly(
                                id=f"N-{len(anomalies)+1:03d}",
                                doc_id=doc_id,
                                article=art_key,
                                expected=last_num_int + 1,
                                found=n_val,
                                line=line,
                            )
                        )
                    if (last_num_int == 0 and n_val == 1) or (0 < n_val - last_num_int <= 2):
                        flush_num()
                        cur_num = str(n_val)
                        last_num_int = n_val
                        cur_num_lines = [line]
                        continue
                    elif last_num_int > 0 and n_val == last_num_int:
                        # Duplicate número (e.g., Art. 67.º has two "1." paragraphs):
                        # preserve the exact printed numbering (so n3 is NOT invented!),
                        # and append text to existing paragraph so its children remain visible.
                        if cur_num is not None:
                            cur_num_lines.append(line)
                        continue

            am = ALINEA_RE.match(line)
            if am:
                flush_al()
                cur_al = am.group(1)
                cur_al_lines = [line]
                if cur_num is not None:
                    cur_num_lines.append(line)
                continue

            if cur_al is not None:
                cur_al_lines.append(line)
                if cur_num is not None:
                    cur_num_lines.append(line)
            elif cur_num is not None:
                cur_num_lines.append(line)

        flush_num()

    return provisions, anomalies


EXTERNAL_LAW_RE = re.compile(
    r"(?:C[óo]digo\s+(?:Civil|das\s+Sociedades\s+Comerciais|dos\s+Valores\s+Mobili[áa]rios|Penal|do\s+Trabalho|de\s+Processo)|"
    r"Estatuto\s+da\s+Ordem\s+dos\s+Revisores|"
    r"\bCSC\b|\bCVM\b|\bCdVM\b|\bCMVM\b|\bRGPD\b|\bRJSD\b|"
    r"Decreto-Lei|Lei\s+n\.?[º°]|Regulamento\s+\(UE\)|Regulamento\s+da\s+CMVM|"
    r"Regulamento\s+Geral\s+de\s+Funcionamento|Regulamento\s+Disciplinar|"
    r"Regulamento\s+de\s+Quotas|Regulamento\s+de\s+Admiss[ãa]o|"
    r"Regulamento\s+Interno\s+do\s+Conselho\s+Benfiquista|"
    r"Norma\s+Internacional|IAS\s+\d+|"
    r"Estatutos\s+das\s+Casas)",
    re.I,
)

HISTORICAL_RE = re.compile(
    r"estatutos\s+aprovados\s+por\s+despacho\s+do\s+Subsecret[áa]rio\s+de\s+Estado.*?1948",
    re.I,
)


def resolve_target_doc(src_doc: str, context_before: str, context_after: str) -> tuple[Optional[str], str]:
    ctx = context_after[:160]
    if HISTORICAL_RE.search(ctx):
        return None, "historical"

    if EXTERNAL_LAW_RE.search(ctx):
        m_ext = EXTERNAL_LAW_RE.search(ctx)
        prefix = ctx[: m_ext.start()]
        if not re.search(r"(?:presente|destes?\s+Estatutos|dos\s+Estatutos|deste\s+Regulamento)", prefix, re.I):
            return None, "external"

    if re.search(r"^\s*,?\s*(?:dos?\s+presentes?\s+(?:Estatutos|Regulamento)|destes?\s+Estatutos|deste\s+Regulamento)", ctx, re.I):
        return src_doc, "internal"

    if re.search(
        r"^\s*(?:,\s*e\s+n\.?[º°]\s*\d+\s*)?,?\s*(?:dos?\s+Estatutos(?:\s+de\s+2025|\s+d[oa]\s+(?:Clube|Sociedade|Sport\s+Lisboa\s+e\s+Benfica|SAD))?)",
        ctx,
        re.I,
    ):
        if src_doc.startswith("clube_"):
            return "clube_estatutos_2025", ("internal" if src_doc == "clube_estatutos_2025" else "cross_doc")
        return "sad_estatutos", ("internal" if src_doc == "sad_estatutos" else "cross_doc")

    if re.search(r"^\s*,?\s*do\s+Regulamento\s+do\s+(?:Conselho\s+de\s+Administra[çc][ãa]o|CA\b)", ctx, re.I):
        return "sad_reg_ca", ("internal" if src_doc == "sad_reg_ca" else "cross_doc")
    if re.search(r"^\s*,?\s*do\s+Regulamento\s+da\s+(?:Comiss[ãa]o\s+Executiva|CE\b)", ctx, re.I):
        return "sad_reg_ce", ("internal" if src_doc == "sad_reg_ce" else "cross_doc")
    if re.search(r"^\s*,?\s*do\s+Regulamento\s+do\s+(?:Conselho\s+Fiscal|CF\b)", ctx, re.I):
        return "sad_reg_cf", ("internal" if src_doc == "sad_reg_cf" else "cross_doc")
    if re.search(r"^\s*,?\s*do\s+Regulamento\s+(?:de|sobre)\s+Transa[çc][õo]es\s+com\s+Partes\s+Relacionadas", ctx, re.I):
        return "sad_reg_pr_2026", ("internal" if src_doc == "sad_reg_pr_2026" else "cross_doc")
    if re.search(r"^\s*,?\s*do\s+Regulamento\s+Eleitoral", ctx, re.I):
        if src_doc.startswith("clube_"):
            return "clube_reg_eleitoral_2025", ("internal" if src_doc == "clube_reg_eleitoral_2025" else "cross_doc")

    # Check if "nos Estatutos, nomeadamente nos" immediately precedes the citation!
    if re.search(r"nos\s+Estatutos\s*,\s*(?:nomeadamente|designadamente|em\s+especial)\s+n[oa]s?\s*$", context_before, re.I):
        if src_doc.startswith("clube_"):
            return "clube_estatutos_2025", ("internal" if src_doc == "clube_estatutos_2025" else "cross_doc")
        return "sad_estatutos", ("internal" if src_doc == "sad_estatutos" else "cross_doc")

    clause = re.split(r"[.;\n]", ctx)[0]
    if EXTERNAL_LAW_RE.search(clause):
        return None, "external"

    return src_doc, "internal"


@dataclass
class Reference:
    ref_id: str
    source_id: str
    source_doc: str
    raw_match: str
    context: str
    target_doc: Optional[str]
    target_id: Optional[str]
    scope: str   # internal | cross_doc | external | historical
    kind: str    # explicit | relative
    status: str  # valid | missing_target | self_citation | external | historical


def extract_references(provisions: list[Provision]) -> list[Reference]:
    prov_ids = {p.id for p in provisions}
    doc_articles: dict[str, list[str]] = {}
    for p in provisions:
        if p.numero is None and p.alinea is None:
            doc_articles.setdefault(p.doc_id, []).append(p.article)

    children_of: dict[str, list[Provision]] = {}
    for p in provisions:
        if p.alinea is not None:
            parent = f"{p.doc_id}:art{p.article}:n{p.numero}" if p.numero else f"{p.doc_id}:art{p.article}"
            children_of.setdefault(parent, []).append(p)
        elif p.numero is not None:
            parent = f"{p.doc_id}:art{p.article}"
            children_of.setdefault(parent, []).append(p)

    scan_units: list[tuple[Provision, str]] = []
    for p in provisions:
        kids = children_of.get(p.id, [])
        if not kids:
            scan_units.append((p, p.text))
        else:
            first_kid_prefix = kids[0].text[:25]
            idx = p.text.find(first_kid_prefix)
            if idx > 0:
                scan_units.append((p, p.text[:idx]))

    refs: list[Reference] = []
    ref_counter = 0

    def add_ref(
        p: Provision,
        raw_match: str,
        start: int,
        end: int,
        full_text: str,
        target_doc: Optional[str],
        target_id: Optional[str],
        scope: str,
        kind: str,
    ) -> None:
        nonlocal ref_counter
        ref_counter += 1
        ctx = full_text[max(0, start - 60) : min(len(full_text), end + 110)].replace("\n", " ")
        src_art = f"{p.doc_id}:art{p.article}"
        if scope in ("external", "historical"):
            status = scope
        elif target_id is None:
            status = "missing_target"
        elif target_id not in prov_ids:
            status = "missing_target"
        elif scope == "internal" and kind == "explicit" and target_id == src_art:
            status = "self_citation"
        else:
            status = "valid"
        refs.append(
            Reference(
                ref_id=f"R-{ref_counter:04d}",
                source_id=p.id,
                source_doc=p.doc_id,
                raw_match=raw_match,
                context=ctx,
                target_doc=target_doc,
                target_id=target_id,
                scope=scope,
                kind=kind,
                status=status,
            )
        )

    ART_TOK = r"(?:artigo|art\.?[º°]?)"
    NUM_TOK = r"(?:n\.?[º°]|nr\.?|n[úu]mero)"

    PATTERNS = [
        # 1a. artigo Y.º, n.º K, alíneas a) e b)
        (
            "art_num_als",
            re.compile(
                rf"{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*\s*,\s*{NUM_TOK}\s*(\d{{1,2}})\s*,\s*al[íi]neas\s+([a-z])\)\s*e\s*([a-z])\)",
                re.I,
            ),
        ),
        # 1b. alínea x) do n.º/número K do artigo Y.º(-A)
        (
            "al_num_art",
            re.compile(
                rf"al[íi]nea\s+([a-z]{{1,2}})\)\s*,?\s*do\s+{NUM_TOK}\s*(\d{{1,2}})\s*,?\s*do\s+{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*",
                re.I,
            ),
        ),
        # 2. artigo Y.º(-A), n.º K, alínea x)
        (
            "art_num_al",
            re.compile(
                rf"{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*\s*,\s*{NUM_TOK}\s*(\d{{1,2}})\s*,\s*al[íi]nea\s+([a-z]{{1,2}})\)",
                re.I,
            ),
        ),
        # 3. alínea x) do artigo Y.º(-A)
        (
            "al_art",
            re.compile(
                rf"al[íi]nea\s+([a-z]{{1,2}})\)\s*,?\s*do\s+{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*",
                re.I,
            ),
        ),
        # 4. artigo Y.º(-A), alínea x)
        (
            "art_al",
            re.compile(
                rf"{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*\s*,\s*al[íi]nea\s+([a-z]{{1,2}})\)",
                re.I,
            ),
        ),
        # 5. n.º/número K do artigo/art.º Y.º(-A)
        (
            "num_art",
            re.compile(
                rf"{NUM_TOK}\s*(\d{{1,2}})\s*,?\s*do\s+{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*",
                re.I,
            ),
        ),
        # 6. artigo Y.º(-A), n.º K
        (
            "art_num",
            re.compile(
                rf"{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*\s*,\s*{NUM_TOK}\s*(\d{{1,2}})",
                re.I,
            ),
        ),
        # 7. alínea x) do número anterior
        (
            "al_prev_num",
            re.compile(rf"al[íi]nea\s+([a-z]{{1,2}})\)\s*,?\s*do\s+{NUM_TOK}\s+anterior", re.I),
        ),
        # 8. alínea x) do número seguinte
        (
            "al_next_num",
            re.compile(rf"al[íi]nea\s+([a-z]{{1,2}})\)\s*,?\s*do\s+{NUM_TOK}\s+seguinte", re.I),
        ),
        # 9. alínea x) do n.º K (same article)
        (
            "al_num_same",
            re.compile(rf"al[íi]nea\s+([a-z]{{1,2}})\)\s*,?\s*do\s+{NUM_TOK}\s*(\d{{1,2}})(?!\s*,?\s*do\s+{ART_TOK})", re.I),
        ),
        # 10. n.º K do artigo anterior / seguinte
        (
            "num_rel_art",
            re.compile(rf"{NUM_TOK}\s*(\d{{1,2}})\s*,?\s*do\s+{ART_TOK}\s+(anterior|seguinte)", re.I),
        ),
        # 11. artigos X.º, Y.º e Z.º
        (
            "arts_multi",
            re.compile(r"\bartigos\s+(\d{1,3})[\.º°]*(?:\s*,\s*(\d{1,3})[\.º°]*)*\s+e\s+(\d{1,3})[\.º°]*", re.I),
        ),
        # 12. artigo Y.º(-A) standalone
        (
            "art_only",
            re.compile(rf"\b{ART_TOK}\s+(\d{{1,3}})[\.º°]*(?:\s*-\s*([A-Z]))?[\.º°]*", re.I),
        ),
        # 13. número anterior
        (
            "prev_num",
            re.compile(rf"\b(?:do|no|ao|pelo)\s+{NUM_TOK}\s+anterior\b", re.I),
        ),
        # 14. número seguinte
        (
            "next_num",
            re.compile(rf"\b(?:do|no|ao|pelo)\s+{NUM_TOK}\s+seguinte\b", re.I),
        ),
        # 15. artigo anterior / seguinte
        (
            "rel_art",
            re.compile(rf"\b(?:do|no|ao|pelo)\s+{ART_TOK}\s+(anterior|seguinte)\b", re.I),
        ),
    ]

    for p, txt in scan_units:
        used_spans: list[tuple[int, int]] = []

        def overlaps(s: int, e: int) -> bool:
            return any(not (e <= us or s >= ue) for us, ue in used_spans)

        for pname, pat in PATTERNS:
            for m in pat.finditer(txt):
                s, e = m.span()
                if overlaps(s, e):
                    continue
                after = txt[e:]
                before = txt[max(0, s - 60) : s]
                if s == 0 and pname == "art_only":
                    continue

                if pname == "art_num_als":
                    tdoc, scope = resolve_target_doc(p.doc_id, before, after)
                    used_spans.append((s, e))
                    if scope in ("external", "historical") or tdoc is None:
                        add_ref(p, m.group(0), s, e, txt, None, None, scope, "explicit")
                        continue
                    art, suf, n, a1, a2 = m.group(1), m.group(2), str(int(m.group(3))), m.group(4).lower(), m.group(5).lower()
                    for al in (a1, a2):
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:n{n}:{al}"
                        add_ref(p, f"{m.group(0)} [{al})]", s, e, txt, tdoc, tid, scope, "explicit")

                elif pname in ("al_num_art", "art_num_al", "al_art", "art_al", "num_art", "art_num", "art_only"):
                    tdoc, scope = resolve_target_doc(p.doc_id, before, after)
                    used_spans.append((s, e))
                    if scope in ("external", "historical") or tdoc is None:
                        add_ref(p, m.group(0), s, e, txt, None, None, scope, "explicit")
                        continue
                    if pname == "al_num_art":
                        al, n, art, suf = m.group(1).lower(), str(int(m.group(2))), m.group(3), m.group(4)
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:n{n}:{al}"
                    elif pname == "art_num_al":
                        art, suf, n, al = m.group(1), m.group(2), str(int(m.group(3))), m.group(4).lower()
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:n{n}:{al}"
                    elif pname == "al_art":
                        al, art, suf = m.group(1).lower(), m.group(2), m.group(3)
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:{al}"
                    elif pname == "art_al":
                        art, suf, al = m.group(1), m.group(2), m.group(3).lower()
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:{al}"
                    elif pname == "num_art":
                        n, art, suf = str(int(m.group(1))), m.group(2), m.group(3)
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:n{n}"
                    elif pname == "art_num":
                        art, suf, n = m.group(1), m.group(2), str(int(m.group(3)))
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}:n{n}"
                    else:
                        art, suf = m.group(1), m.group(2)
                        tid = f"{tdoc}:art{norm_art_id(art, suf)}"
                    add_ref(p, m.group(0), s, e, txt, tdoc, tid, scope, "explicit")

                elif pname == "arts_multi":
                    tdoc, scope = resolve_target_doc(p.doc_id, before, after)
                    used_spans.append((s, e))
                    nums = re.findall(r"\d{1,3}", m.group(0))
                    for art in nums:
                        if scope in ("external", "historical") or tdoc is None:
                            add_ref(p, m.group(0), s, e, txt, None, None, scope, "explicit")
                        else:
                            tid = f"{tdoc}:art{norm_art_id(art)}"
                            add_ref(p, f"{m.group(0)} [{art}.º]", s, e, txt, tdoc, tid, scope, "explicit")

                elif pname == "al_prev_num":
                    used_spans.append((s, e))
                    al = m.group(1).lower()
                    if p.numero is not None:
                        prev_n = int(p.numero) - 1
                        tid = f"{p.doc_id}:art{p.article}:n{prev_n}:{al}"
                        add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

                elif pname == "al_next_num":
                    used_spans.append((s, e))
                    al = m.group(1).lower()
                    if p.numero is not None:
                        next_n = int(p.numero) + 1
                        tid = f"{p.doc_id}:art{p.article}:n{next_n}:{al}"
                        add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

                elif pname == "al_num_same":
                    if EXTERNAL_LAW_RE.search(after[:60]):
                        continue
                    used_spans.append((s, e))
                    al, n = m.group(1).lower(), str(int(m.group(2)))
                    tid = f"{p.doc_id}:art{p.article}:n{n}:{al}"
                    add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "explicit")

                elif pname == "num_rel_art":
                    used_spans.append((s, e))
                    n = str(int(m.group(1)))
                    direction = m.group(2).lower()
                    alist = doc_articles.get(p.doc_id, [])
                    idx = alist.index(p.article) if p.article in alist else -1
                    t_idx = idx - 1 if direction == "anterior" else idx + 1
                    tid = f"{p.doc_id}:art{alist[t_idx]}:n{n}" if 0 <= t_idx < len(alist) else f"{p.doc_id}:art_OOB:n{n}"
                    add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

                elif pname == "prev_num":
                    used_spans.append((s, e))
                    prev_n = (int(p.numero) - 1) if p.numero is not None else 0
                    tid = f"{p.doc_id}:art{p.article}:n{prev_n}"
                    add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

                elif pname == "next_num":
                    used_spans.append((s, e))
                    next_n = (int(p.numero) + 1) if p.numero is not None else 2
                    tid = f"{p.doc_id}:art{p.article}:n{next_n}"
                    add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

                elif pname == "rel_art":
                    used_spans.append((s, e))
                    direction = m.group(1).lower()
                    alist = doc_articles.get(p.doc_id, [])
                    idx = alist.index(p.article) if p.article in alist else -1
                    t_idx = idx - 1 if direction == "anterior" else idx + 1
                    tid = f"{p.doc_id}:art{alist[t_idx]}" if 0 <= t_idx < len(alist) else f"{p.doc_id}:art_OOB"
                    add_ref(p, m.group(0), s, e, txt, p.doc_id, tid, "internal", "relative")

    return refs


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_provs: list[Provision] = []
    all_anomalies: list[NumberingAnomaly] = []
    for doc in manifest:
        txt = (ROOT / doc["text_file"]).read_text(encoding="utf-8")
        provs, anomalies = parse_document(doc["id"], txt)
        all_provs.extend(provs)
        all_anomalies.extend(anomalies)

    refs = extract_references(all_provs)
    by_status: dict[str, int] = {}
    for r in refs:
        by_status[r.status] = by_status.get(r.status, 0) + 1

    print(f"Documents : {len(manifest)}")
    print(f"Provisions: {len(all_provs)}")
    print(f"References: {len(refs)} -> {by_status}")
    print(f"Numbering anomalies: {len(all_anomalies)}")
    for a in all_anomalies:
        print(f"  [{a.id}] {a.doc_id}:art{a.article} expected n.{a.expected}, found n.{a.found} | {a.line[:90]}")

    defects = [r for r in refs if r.status in ("missing_target", "self_citation")]
    print(f"\n=== STRUCTURAL DEFECTS ({len(defects)}) ===")
    for r in defects:
        print(f"[{r.ref_id}] {r.status:14s} | {r.source_id} -> {r.target_id} ({r.scope}/{r.kind})")
        print(f"    match : {r.raw_match!r}")
        print(f"    ctx   : {r.context}")

    out = {
        "provisions": [asdict(p) for p in all_provs],
        "references": [asdict(r) for r in refs],
        "numbering_anomalies": [asdict(a) for a in all_anomalies],
        "summary": {
            "documents": len(manifest),
            "provisions": len(all_provs),
            "references": len(refs),
            "by_status": by_status,
            "numbering_anomalies": len(all_anomalies),
        },
    }
    (ROOT / "data" / "parsed.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
