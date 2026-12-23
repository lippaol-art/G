"""Test ekstraktora katalogu na stronie PDF 22 (wymaga lokalnego PDF) oraz test dymny przeglądarki (Node + Playwright)."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT


def rimmer_pdf():
    for c in (os.environ.get("FL_RIMMER_PDF"), ROOT / "SOURCES/downloads/rimmer/Freelander_Web_Cat_070517.pdf"):
        if c and Path(c).is_file():
            return Path(c)
    return None


@pytest.mark.skipif(rimmer_pdf() is None, reason="brak lokalnego PDF katalogu – python SOURCES/fetch_sources.py --only rimmer_catalog")
def test_extractor_page_22(tmp_path):
    out = tmp_path / "rows.json"
    subprocess.run([sys.executable, str(ROOT / "DATABASE/tools/extract_rimmer_catalog.py"), str(rimmer_pdf()), str(out),
                    "--pages", "22"], check=True, capture_output=True)
    rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    blk = [r for r in rows if r["part_no"] == "LCF104180"]
    assert len(blk) == 1
    b = blk[0]
    assert (b["section"], b["page_printed"], b["column"], b["qty"]) == ("Cylinder Block", 21, 1, "1")
    assert "L SERIES" in b["banner"]
    assert any(r["part_no"] == "LBB110410E" and r["section"] == "Stripped & Short Engines" for r in rows)


def _node_playwright():
    if shutil.which("node") is None:
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _node_playwright(), reason="brak Node.js z pakietem playwright")
def test_viewer_smoke():
    r = subprocess.run(["node", str(ROOT / "TESTS/viewer_smoke.cjs")], cwd=ROOT, capture_output=True, text=True,
                       timeout=900)
    print(r.stdout)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]
