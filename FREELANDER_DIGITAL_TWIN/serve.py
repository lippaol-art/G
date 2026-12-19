#!/usr/bin/env python3
"""Lokalny serwer przeglądarki cyfrowego bliźniaka (alternatywa dla START_WINDOWS.bat; Windows/Linux/macOS).

Użycie:  python serve.py [--port 8314] [--no-browser]
Serwuje wyłącznie folder projektu, tylko na 127.0.0.1, i otwiera GAME/index.html.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
        ".glb": "model/gltf-binary", ".gltf": "model/gltf+json", ".step": "application/step", ".stl": "model/stl",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8314)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    handler = functools.partial(Handler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler) as srv:
        url = f"http://localhost:{a.port}/GAME/index.html"
        print(f"Serwer: {url}  (Ctrl+C kończy)")
        if not a.no_browser:
            webbrowser.open(url)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
