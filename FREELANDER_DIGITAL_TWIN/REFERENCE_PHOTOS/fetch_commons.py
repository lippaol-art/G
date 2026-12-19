#!/usr/bin/env python3
"""Pobiera zdjęcia referencyjne Freelandera I z Wikimedia Commons (wolne licencje) wraz z metadanymi autorstwa.

Użycie:
    python REFERENCE_PHOTOS/fetch_commons.py [--category "Land Rover Freelander (1st generation)"] [--depth 1] [--limit 200]
                                             [--width 1600] [--dry-run]
Wynik: REFERENCE_PHOTOS/commons/<plik>.jpg + REFERENCE_PHOTOS/commons/index.json
       (tytuł, autor, licencja, adres opisu, rozmiar, sha256). Folder jest w .gitignore – zdjęcia mają różne licencje
       (CC BY / CC BY-SA / PD) i wymagają podania autora przy publikacji.

Zasady: jedno żądanie naraz, przerwa między pobraniami, obsługa HTTP 429 (Retry-After). Nagłówek User-Agent jest
ogólny; jeśli chcesz podać własny kontakt (zalecenie Wikimedia), ustaw zmienną COMMONS_UA_CONTACT.
Zdjęcia nie mają skali – wymiary odczytane z nich mają status C (po kalibracji do znanego wymiaru) lub D.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "REFERENCE_PHOTOS" / "commons"
API = "https://commons.wikimedia.org/w/api.php"
UA = "FreelanderTwinResearch/0.1 (personal research; urllib)" + (
    f" {os.environ['COMMONS_UA_CONTACT']}" if os.environ.get("COMMONS_UA_CONTACT") else "")


def get(url: str, tries: int = 5) -> bytes:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and k < tries - 1:
                wait = int(e.headers.get("Retry-After") or 0) or 10 * (k + 1)
                print(f"  HTTP {e.code} – czekam {wait} s")
                time.sleep(wait)
                continue
            raise
    raise RuntimeError("nieosiągalne")


def api(**params) -> dict:
    params.update(format="json", formatversion="2")
    return json.loads(get(API + "?" + urllib.parse.urlencode(params)))


def members(category: str, cmtype: str) -> list[str]:
    out, cont = [], {}
    while True:
        d = api(action="query", list="categorymembers", cmtitle=f"Category:{category}", cmtype=cmtype, cmlimit="500", **cont)
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = {"cmcontinue": d["continue"]["cmcontinue"]}


def strip_html(s: str | None) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def write_attribution(index: dict) -> None:
    """REFERENCE_PHOTOS/commons/ATTRIBUTION.md – autor, licencja i źródło każdego zdjęcia (wymóg licencji CC)."""
    lines = ["# Zdjęcia referencyjne z Wikimedia Commons – autorstwo i licencje", "",
             "Plik generowany przez `REFERENCE_PHOTOS/fetch_commons.py`. Zdjęcia są miniaturami (zmiana rozmiaru przez "
             "Wikimedia), bez innych zmian. Wymiary odczytane ze zdjęć: status C/D (brak skali).", "",
             "| Plik | Autor | Licencja | Źródło |", "|---|---|---|---|"]
    for name, e in sorted(index.items()):
        lic = f"[{e['license']}]({e['license_url']})" if e.get("license_url") else (e.get("license") or "?")
        lines.append(f"| `{name}` | {(e.get('author') or '?').replace('|', '/')} | {lic} | {e['description_url']} |")
    (OUT / "ATTRIBUTION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--category", default="Land Rover Freelander (1st generation)")
    ap.add_argument("--depth", type=int, default=1, help="głębokość podkategorii (0 = tylko wskazana)")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--width", type=int, default=1600, help="szerokość miniatury w px")
    ap.add_argument("--dry-run", action="store_true", help="tylko lista plików i licencji, bez pobierania obrazów")
    ap.add_argument("--match", default="", help="wyrażenie regularne filtrujące tytuły plików (np. \"1998|1999|2000\")")
    a = ap.parse_args(argv)

    cats, files, seen = [(a.category, 0)], [], set()
    while cats and len(files) < a.limit:
        cat, depth = cats.pop(0)
        if cat in seen:
            continue
        seen.add(cat)
        files += [f for f in members(cat, "file") if f not in files]
        if depth < a.depth:
            cats += [(c.split(":", 1)[1], depth + 1) for c in members(cat, "subcat")]
    if a.match:
        files = [f for f in files if re.search(a.match, f, re.I)]
    files = files[: a.limit]
    print(f"Plików w kategorii (z podkategoriami do głębokości {a.depth}): {len(files)}")

    OUT.mkdir(parents=True, exist_ok=True)
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
    failed: list[str] = []
    for i in range(0, len(files), 40):
        batch = files[i:i + 40]
        d = api(action="query", prop="imageinfo", titles="|".join(batch), iiprop="url|size|mime|extmetadata",
                iiurlwidth=str(a.width))
        for page in d["query"]["pages"]:
            if not page.get("imageinfo"):
                continue
            ii = page["imageinfo"][0]
            if ii.get("mime") not in ("image/jpeg", "image/png"):
                continue
            md = ii.get("extmetadata", {})
            entry = {
                "title": page["title"], "description_url": ii.get("descriptionurl"),
                "author": strip_html(md.get("Artist", {}).get("value")),
                "license": md.get("LicenseShortName", {}).get("value"), "license_url": md.get("LicenseUrl", {}).get("value"),
                "date": strip_html(md.get("DateTimeOriginal", {}).get("value")),
                "original_size_px": [ii.get("width"), ii.get("height")],
                "dimension_status": "C/D – zdjęcie bez skali", "my1999_check": "do oceny (kierunkowskazy, zderzaki, lampy)",
            }
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", page["title"].split(":", 1)[1])
            if a.dry_run:
                print(f"  {page['title']} | {entry['license']} | {entry['author'][:60]}")
                continue
            dest = OUT / name
            entry["file"] = name
            entry["image_note"] = f"miniatura {a.width} px wygenerowana przez Wikimedia (zmiana rozmiaru, bez innych zmian)"
            if not dest.exists():
                try:
                    dest.write_bytes(get(ii.get("thumburl") or ii["url"]))
                except (urllib.error.URLError, RuntimeError) as e:
                    failed.append(page["title"])
                    print(f"  [pominięto] {page['title']}: {e}")
                    continue
                time.sleep(1.0)
            entry["sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
            index[name] = entry
            index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")   # zapis na bieżąco
            print(f"  [ok] {name} ({entry['license']})", flush=True)
    if not a.dry_run:
        write_attribution(index)
        print(f"Zapisano {len(index)} wpisów: {index_path.relative_to(ROOT)} (+ ATTRIBUTION.md)")
    if failed:
        print(f"Nie pobrano ({len(failed)}): uruchom ponownie później – " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
