#!/usr/bin/env python3
"""Download official public SL Benfica (Clube + SAD) documents listed in data/manifest.json."""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data" / "manifest.json"
RAW_DIR = ROOT / "data" / "raw"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    force = "--force" in sys.argv
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    for doc in manifest:
        out = RAW_DIR / doc["raw_file"]
        expected = doc.get("raw_sha256")
        if out.exists() and not force:
            actual = sha256_bytes(out.read_bytes())
            status = "MATCH" if (not expected or actual == expected) else "CHANGED"
            print(f"CACHED ({status:7s}) {doc['raw_file']:48s} {actual[:12]}")
            continue

        req = urllib.request.Request(doc["source_url"], headers={"User-Agent": USER_AGENT})
        data = urllib.request.urlopen(req, timeout=30).read()
        out.write_bytes(data)
        actual = sha256_bytes(data)
        note = ""
        if expected and actual != expected:
            note = f"  [WARNING: upstream changed vs manifest {expected[:12]}]"
        print(f"FETCHED         {doc['raw_file']:48s} {len(data):8d} bytes  {actual[:12]}{note}")


if __name__ == "__main__":
    main()
