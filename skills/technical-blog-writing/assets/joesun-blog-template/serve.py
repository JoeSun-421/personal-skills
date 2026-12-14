#!/usr/bin/env python3
"""Local preview server for JoeSun's Editorial Blog Template.

Usage:
    python3 serve.py                 # Build & serve dist/ on 127.0.0.1:4321
    python3 serve.py --port 8080     # Custom port
    python3 serve.py --no-build      # Serve existing dist/ without rebuilding
"""
from __future__ import annotations

import argparse
import http.server
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"


class CleanUrlHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def do_GET(self) -> None:
        raw_path = self.path.split("?", 1)[0]
        if raw_path != "/" and not Path(self.translate_path(raw_path)).exists():
            candidate = Path(self.translate_path(raw_path.rstrip("/") + ".html"))
            if candidate.is_file():
                self.path = raw_path.rstrip("/") + ".html"
        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview JoeSun's Blog locally")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4321)
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()

    if not args.no_build or not DIST.exists():
        subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)

    server = http.server.ThreadingHTTPServer((args.host, args.port), CleanUrlHandler)
    print(f"Serving {DIST} at http://{args.host}:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
