#!/usr/bin/env python3
"""Unit and regression tests for BenficaLean's parser, cross-reference auditor, and Lean encoder."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from generate_lean import encode_prov_key  # noqa: E402
from parse_and_audit import extract_references, parse_document  # noqa: E402


class TestParserAndAuditor(unittest.TestCase):
    def test_duplicate_numero_detected_and_dangling_ref_caught(self) -> None:
        sample = """
Artigo 67.º
Constituição da Direção
1. A Direção é constituída por:
a) Presidente;
b) Vice-Presidentes.
1. O Presidente terá 15 anos de sócio.
2. Na sua primeira reunião:
a) Designar o Vice-Presidente substituto.

Artigo 69.º
Funcionamento
1. A Direção delibera sobre tudo.
2. O Clube fica vinculado nos termos do artigo 69.º destes Estatutos.
3. O Presidente é substituído nos termos da alínea a) do n.º 3 do artigo 67.º.
"""
        provs, anomalies = parse_document("clube_estatutos_2025", sample)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual((anomalies[0].article, anomalies[0].expected, anomalies[0].found), ("67", 2, 1))

        refs = extract_references(provs)
        by_target = {r.target_id: r for r in refs}
        self.assertEqual(by_target["clube_estatutos_2025:art69"].status, "self_citation")
        self.assertEqual(by_target["clube_estatutos_2025:art67:n3:a"].status, "missing_target")

    def test_external_and_historical_references_not_flagged(self) -> None:
        sample = """
Artigo 1.º
Remissões
1. É mantida a regalia do n.º 10 do artigo 17.º dos estatutos aprovados por despacho do Subsecretário de Estado da Educação Nacional de 8 de setembro de 1948.
2. Nos termos dos artigos 73.º e 78.º do Estatuto da Ordem dos Revisores Oficiais de Contas.
"""
        provs, anomalies = parse_document("clube_estatutos_2025", sample)
        self.assertEqual(anomalies, [])
        refs = extract_references(provs)
        statuses = {r.status for r in refs}
        self.assertEqual(statuses, {"historical", "external"})

    def test_relative_ref_without_numeros_caught(self) -> None:
        sample = """
Artigo 31.º
Contagem
Operações:
a) Contar votos.
b) Apurar totais.
c) Terminado o apuramento como previsto no número anterior, lavrar ata.
"""
        provs, _ = parse_document("clube_reg_eleitoral_2021_repub2025", sample)
        refs = extract_references(provs)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0].status, "missing_target")
        self.assertEqual(refs[0].target_id, "clube_reg_eleitoral_2021_repub2025:art31:n0")

    def test_parsed_corpus_and_key_bijection(self) -> None:
        parsed = json.loads((ROOT / "data" / "parsed.json").read_text(encoding="utf-8"))
        provs = parsed["provisions"]
        keys = [encode_prov_key(p["id"]) for p in provs]
        self.assertEqual(len(keys), len(set(keys)), "Provision key encoding must be injective")
        self.assertEqual(parsed["summary"]["documents"], 9)
        self.assertEqual(parsed["summary"]["provisions"], 1307)
        self.assertEqual(parsed["summary"]["by_status"]["valid"], 115)
        self.assertEqual(parsed["summary"]["by_status"]["missing_target"], 7)
        self.assertEqual(parsed["summary"]["by_status"]["self_citation"], 1)
        self.assertEqual(parsed["summary"]["numbering_anomalies"], 1)


if __name__ == "__main__":
    unittest.main()
