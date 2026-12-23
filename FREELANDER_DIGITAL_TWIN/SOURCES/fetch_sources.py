#!/usr/bin/env python3
"""Pobieranie materiałów źródłowych, których NIE ma w repozytorium (prawa autorskie / rozmiar) – lokalnie, do
SOURCES/downloads/. Pobiera tylko z oficjalnych, publicznych adresów; nie obchodzi logowania ani płatności.

Użycie:
    python SOURCES/fetch_sources.py --list
    python SOURCES/fetch_sources.py --only rimmer_catalog
    python SOURCES/fetch_sources.py --only nhtsa_4617
    python SOURCES/fetch_sources.py --only thingiverse        (kontrola/ponowne pobranie plików z repozytorium)
    python SOURCES/fetch_sources.py --only sketchfab_l314     (wymaga SKETCHFAB_API_TOKEN – darmowe konto Sketchfab)

Każdy plik jest sprawdzany: rozmiar i/lub MD5/SHA-256 zgodne z SOURCES/sources_catalog.json.
Licencje: katalog Rimmer Bros – użytek osobisty, bez redystrybucji; model Sketchfab – CC BY 4.0 (wymaga podania
autora przy publikacji). Szczegóły: SOURCES/sources_catalog.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DL = ROOT / "SOURCES" / "downloads"
UA = "FreelanderTwinResearch/0.1 (personal research; urllib)"

ITEMS = {
    "rimmer_catalog": [dict(src="SRC-RIMMER-CAT-2017",
                            url="https://rimmerbros.com/images/PDFs/Freelander_Web_Cat_070517.pdf",
                            dest="rimmer/Freelander_Web_Cat_070517.pdf", size=27998132,
                            sha256="80d1fce38820421ed5080d864bf2061a13a78585f589b7ccd4bc55042d03fb02")],
    "nhtsa_4617": [dict(src="SRC-IA-NHTSA-4617",
                        url="https://archive.org/download/SafetyComplianceTestingForFmvss201u2004LandRoverFreelander/4617.pdf",
                        dest="SafetyComplianceTestingForFmvss201u2004LandRoverFreelander/4617.pdf", size=13744396,
                        md5="839f346c971ed3cf486583ca6ef47649")],
    "thingiverse": [
        dict(src="SRC-IA-TV-5824591",
             url="https://archive.org/download/thingiverse-5824591/Land_Rover_Freelander_1_carpet_Clips_5824591_5824591.zip",
             dest="thingiverse-5824591/Land_Rover_Freelander_1_carpet_Clips_5824591.zip", size=91527,
             md5="b20a6b775daa19e877ab532601f68157"),
        dict(src="SRC-IA-TV-572862", url="https://archive.org/download/thingiverse-572862/LRT-60-010_1_572862.zip",
             dest="thingiverse-572862/LRT-60-010_1_572862.zip", size=65788, md5="fa406ceb04f0060e1b83c424f493fb86"),
        dict(src="SRC-IA-TV-2962961",
             url="https://archive.org/download/thingiverse-2962961/Land_Rover_locking_wheel_nut_covers_2962961.zip",
             dest="thingiverse-2962961/Land_Rover_locking_wheel_nut_covers_2962961.zip", size=119134,
             md5="3357f0f070e99806df1d1c27902116a3"),
    ],
}
SKETCHFAB_UID = "5b90538391b641d48205cc2bae1205db"   # SRC-SKF-5B905383, CC BY 4.0, autor: szymonpasterczyk


def digest(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path: Path, it: dict) -> list[str]:
    errs = []
    if it.get("size") and path.stat().st_size != it["size"]:
        errs.append(f"rozmiar {path.stat().st_size} ≠ {it['size']}")
    for algo in ("md5", "sha256"):
        if it.get(algo) and digest(path, algo) != it[algo]:
            errs.append(f"{algo} niezgodny")
    return errs


def download(url: str, dest: Path, headers: dict | None = None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(dest)


def fetch_item(it: dict) -> bool:
    dest = DL / it["dest"]
    if dest.is_file() and not verify(dest, it):
        print(f"[ok]    {it['src']}: {dest.relative_to(ROOT)} (już pobrany, sumy zgodne)")
        return True
    print(f"[pobieram] {it['src']}: {it['url']}")
    download(it["url"], dest)
    errs = verify(dest, it)
    if errs:
        print(f"[BŁĄD]  {it['src']}: {', '.join(errs)} – plik mógł zostać zmieniony u źródła; nie używaj go bez sprawdzenia")
        return False
    print(f"[ok]    {it['src']}: {dest.relative_to(ROOT)}")
    return True


def fetch_sketchfab() -> bool:
    token = os.environ.get("SKETCHFAB_API_TOKEN")
    if not token:
        print("[pomijam] sketchfab_l314: ustaw zmienną SKETCHFAB_API_TOKEN (token API z darmowego konta Sketchfab: "
              "Settings → Password & API). Model: CC BY 4.0 – przy publikacji podaj autora.")
        return False
    req = urllib.request.Request(f"https://api.sketchfab.com/v3/models/{SKETCHFAB_UID}/download",
                                 headers={"User-Agent": UA, "Authorization": f"Token {token}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        info = json.load(r)
    fmt = "glb" if "glb" in info else "gltf"
    url = info[fmt]["url"]
    dest = DL / "sketchfab" / f"freelander_mk1_l314_{SKETCHFAB_UID}.{'glb' if fmt == 'glb' else 'zip'}"
    download(url, dest)
    print(f"[ok]    SRC-SKF-5B905383: {dest.relative_to(ROOT)} ({dest.stat().st_size} B, sha256 {digest(dest, 'sha256')})")
    print("        Model artystyczny: wymaga skalowania (rozstaw osi 2555 mm) i weryfikacji – status D/E.")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=[*ITEMS, "sketchfab_l314"], help="pobierz tylko wskazaną grupę")
    ap.add_argument("--list", action="store_true", help="pokaż dostępne grupy")
    a = ap.parse_args(argv)
    if a.list:
        for k, v in ITEMS.items():
            print(k, "→", ", ".join(i["src"] for i in v))
        print("sketchfab_l314 → SRC-SKF-5B905383 (wymaga SKETCHFAB_API_TOKEN)")
        return 0
    groups = [a.only] if a.only else [*ITEMS, "sketchfab_l314"]
    ok = True
    for g in groups:
        if g == "sketchfab_l314":
            ok &= fetch_sketchfab() or not a.only
        else:
            for it in ITEMS[g]:
                ok &= fetch_item(it)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
