#!/usr/bin/env python3
"""Build and preview a showcase-deck-template project locally."""
from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
from pathlib import Path

from build import KIT_DIR, compile_deck


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and serve the showcase deck locally.")
    parser.add_argument("config", nargs="?", default=str(KIT_DIR / "deck.config.json"), help="Path to deck.config.json")
    parser.add_argument("--port", type=int, default=4322, help="Local HTTP port (default: 4322)")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--embed-media", action="store_true", help="Inline local videos/posters into single HTML")
    args = parser.parse_args()

    cfg = Path(args.config).resolve()
    dist_dir = cfg.parent / "dist"
    out = compile_deck(cfg, dist_dir / "index.html", embed_media=args.embed_media)
    print(f"Compiled {out} ({out.stat().st_size:,} bytes)")

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(dist_dir))
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer((args.host, args.port), handler) as httpd:
        print(f"Previewing at http://{args.host}:{args.port}/ (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
