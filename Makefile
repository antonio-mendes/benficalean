.PHONY: fetch extract audit site test lean check all

PYTHON ?= python3

fetch:
	$(PYTHON) scripts/fetch.py

extract:
	uv run --with pypdf --with cryptography python scripts/extract.py

audit:
	$(PYTHON) scripts/parse_and_audit.py
	$(PYTHON) scripts/generate_lean.py

site:
	$(PYTHON) scripts/generate_site.py

test:
	$(PYTHON) -m unittest discover -s tests -v

lean:
	lake build

check: lean
	@echo "Auditing Lean files for forbidden sorry/axiom/admit/native_decide..."
	@$(PYTHON) -c 'import pathlib, re, sys; files = list(pathlib.Path("BenficaLean").rglob("*.lean")) + [pathlib.Path("BenficaLean.lean")]; bad = []; [bad.append((str(f), m.group(0))) for f in files for code in [re.sub(r"/-.*?-/|--[^\n]*", "", f.read_text(), flags=re.S)] for m in re.finditer(r"\b(sorry|axiom|admit|native_decide)\b", code)]; print("OK: 0 forbidden tokens across", len(files), "Lean files") if not bad else (print("FORBIDDEN:", bad), sys.exit(1))'

all: fetch extract audit site test check
