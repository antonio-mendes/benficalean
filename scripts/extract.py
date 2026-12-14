#!/usr/bin/env python3
"""Extract clean text from downloaded SL Benfica Clube and SAD documents."""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
TEXT_DIR = ROOT / "data" / "text"

DOCUMENTS = [
    {
        "id": "clube_estatutos_2025",
        "title": "Estatutos do Sport Lisboa e Benfica (Proposta Final 2025)",
        "entity": "Clube",
        "raw_file": "clube-novos-estatutos-proposta-final-2025.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/clube/estatutos/___Novos-Estatutos-SL-Benfica-proposta-final-2025.pdf",
        "kind": "pdf",
    },
    {
        "id": "clube_reg_eleitoral_2025",
        "title": "Regulamento Eleitoral — Eleições 2025 (publicado 03/09/2025)",
        "entity": "Clube",
        "raw_file": "clube-regulamento-eleitoral-2025-09-03.html",
        "source_url": "https://www.slbenfica.pt/pt-pt/agora/noticias/2025/09/03/clube-benfica-regulamento-eleitoral-para-as-eleicoes-dos-orgaos-sociais-dia-25-de-outubro-2025",
        "kind": "html",
        "start_marker": "REGULAMENTO ELEITORAL\nEleições dos Órgãos Sociais",
        "end_marker": "Fotos:",
    },
    {
        "id": "clube_reg_eleitoral_2021_repub2025",
        "title": "Regulamento Eleitoral (texto de 2021 republicado em 02/10/2025)",
        "entity": "Clube",
        "raw_file": "clube-regulamento-eleitoral-2025-10-02.html",
        "source_url": "https://www.slbenfica.pt/pt-pt/agora/noticias/2025/10/02/clube-benfica-regulamento-eleitoral-para-as-eleicoes-dos-orgaos-sociais-dia-25-de-outubro",
        "kind": "html",
        "start_marker": "Regulamento Eleitoral do\nSport Lisboa e Benfica",
        "end_marker": "Fotos:",
    },
    {
        "id": "sad_estatutos",
        "title": "Estatutos da SL Benfica – Futebol, SAD",
        "entity": "SAD",
        "raw_file": "sad-estatutos.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/estatutos.pdf",
        "kind": "pdf",
    },
    {
        "id": "sad_reg_ca",
        "title": "Regulamento do Conselho de Administração (SAD)",
        "entity": "SAD",
        "raw_file": "sad-regulamento-conselho-administracao.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-conselho-administracao.pdf?v=1",
        "kind": "pdf",
    },
    {
        "id": "sad_reg_ce",
        "title": "Regulamento da Comissão Executiva (SAD)",
        "entity": "SAD",
        "raw_file": "sad-regulamento-comissao-executiva.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-comissao-executiva.pdf?v=1",
        "kind": "pdf",
    },
    {
        "id": "sad_reg_cf",
        "title": "Regulamento do Conselho Fiscal (SAD)",
        "entity": "SAD",
        "raw_file": "sad-regulamento-conselho-fiscal.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/Instituicao/SAD/estatutos-regulamentos/regulamento-conselho-fiscal.pdf",
        "kind": "pdf",
    },
    {
        "id": "sad_reg_ccipr",
        "title": "Regulamento da Comissão de Controlo Interno e Partes Relacionadas (SAD)",
        "entity": "SAD",
        "raw_file": "sad-regulamento-comissao-controlo-interno.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/pdf/instituicao/sad/estatutos-regulamentos/regulamento-da-comissao-de-controlo-interno-e-partes-relacionadas.pdf",
        "kind": "pdf",
    },
    {
        "id": "sad_reg_pr_2026",
        "title": "Regulamento sobre Transações com Partes Relacionadas e Prevenção de Conflitos de Interesses (SAD, junho 2026)",
        "entity": "SAD",
        "raw_file": "sad-regulamento-partes-relacionadas-2026.pdf",
        "source_url": "https://media.slbenfica.pt/-/media/BenficaDP/Images/pdf/instituicao/sad/estatutos-regulamentos/regulamento-transacoes-partes-relacionadas-conflitos-interesses-junho-2026.pdf",
        "kind": "pdf",
    },
]


def extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for idx, page in enumerate(reader.pages, 1):
        txt = page.extract_text() or ""
        # Strip standalone page-number headers/footers like "2/4" or "12"
        lines = [line.rstrip() for line in txt.splitlines()]
        cleaned = []
        for line in lines:
            s = line.strip()
            if re.fullmatch(r"\d+\s*/\s*\d+", s) or re.fullmatch(r"\d{1,2}", s):
                continue
            cleaned.append(line)
        pages.append("\n".join(cleaned))
    text = "\n".join(pages)
    # Fix split ordinals like "Artigo 94.\nº" -> "Artigo 94.º"
    text = re.sub(r"(Artigo\s+\d+\.)\s*\n\s*(º)", r"\1\2", text)
    return text.strip() + "\n"


def extract_html(path: Path, start_marker: str, end_marker: str) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S | re.I)
    clean = re.sub(r"</?(p|div|br|li|h[1-6]|tr)[^>]*>", "\n", clean, flags=re.I)
    clean = re.sub(r"<[^>]+>", "", clean)
    clean = html.unescape(clean).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in clean.splitlines()]
    lines = [l for l in lines if l]
    text = "\n".join(lines)
    start = text.find(start_marker)
    if start < 0:
        raise ValueError(f"Start marker not found in {path}: {start_marker!r}")
    end = text.find(end_marker, start)
    if end < 0:
        end = len(text)
    return text[start:end].strip() + "\n"


def main() -> None:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for doc in DOCUMENTS:
        raw_path = RAW_DIR / doc["raw_file"]
        out_path = TEXT_DIR / f"{doc['id']}.txt"
        if doc["kind"] == "pdf":
            txt = extract_pdf(raw_path)
        else:
            txt = extract_html(raw_path, doc["start_marker"], doc["end_marker"])
        out_path.write_text(txt, encoding="utf-8")
        art_count = len(re.findall(r"(?m)^\s*Artigo\s+\d+", txt))
        raw_sha = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        entry = {
            **doc,
            "raw_sha256": raw_sha,
            "text_file": str(out_path.relative_to(ROOT)),
            "chars": len(txt),
            "approx_articles": art_count,
        }
        manifest.append(entry)
        print(f"OK {doc['id']:35s} chars={len(txt):6d}  articles≈{art_count:3d}")
    (ROOT / "data" / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
