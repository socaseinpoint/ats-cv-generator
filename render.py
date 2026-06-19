#!/usr/bin/env python3
"""CV generator — data + template -> HTML -> PDF (headless Chrome).

No third-party deps (stdlib only). Personal data lives in a JSON file,
the template carries only structure + CSS. Render is a disposable artifact.

Usage:
    python3 render.py [data.json] [-o out/cv.pdf] [-t template.html]

Env:
    CHROME   path to a Chromium/Chrome binary (default: macOS Google Chrome)
"""
import argparse
import http.server
import json
import os
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def build_contacts(contacts):
    parts = [f'<a href="{c["href"]}">{c["label"]}</a>' for c in contacts]
    return '<span class="sep">·</span>'.join(parts)


def build_skills(skills):
    return "\n    ".join(
        f'<p><strong>{s["group"]}:</strong> {s["items"]}</p>' for s in skills
    )


def build_experience(jobs):
    blocks = []
    for j in jobs:
        bullets = "\n        ".join(f"<li>{b}</li>" for b in j.get("bullets", []))
        blocks.append(
            f'''<div class="job">
      <div class="row">
        <span class="role">{j["role"]}</span>
        <span class="date">{j["date"]}</span>
      </div>
      <div class="ctx">{j["ctx"]}</div>
      <ul>
        {bullets}
      </ul>
    </div>'''
        )
    return "\n\n    ".join(blocks)


def render_html(data, template):
    tokens = {
        "name": data["name"],
        "title": data["title"],
        "location": data["location"],
        "contacts": build_contacts(data["contacts"]),
        "summary": data["summary"],
        "skills": build_skills(data["skills"]),
        "experience": build_experience(data["experience"]),
        "languages": data["languages"],
    }
    html = template
    for key, val in tokens.items():
        html = html.replace("{{" + key + "}}", str(val))
    return html


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args, **kwargs):
        pass


def serve(directory, port):
    handler = lambda *a, **k: QuietHandler(*a, directory=directory, **k)
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def render_pdf(html, out_path, chrome):
    if not Path(chrome).exists():
        sys.exit(f"Chrome not found at: {chrome}\nSet CHROME=/path/to/chrome")
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "cv.html").write_text(html, encoding="utf-8")
        port = free_port()
        httpd = serve(tmp, port)
        try:
            subprocess.run(
                [
                    chrome, "--headless=new", "--disable-gpu",
                    "--no-margins", "--no-pdf-header-footer",
                    f"--print-to-pdf={out_path}",
                    f"http://127.0.0.1:{port}/cv.html",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", nargs="?", default=str(HERE / "cv.example.json"))
    ap.add_argument("-o", "--out", default=str(HERE / "out" / "cv.pdf"))
    ap.add_argument("-t", "--template", default=str(HERE / "template.html"))
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    template = Path(args.template).read_text(encoding="utf-8")
    html = render_html(data, template)

    chrome = os.environ.get("CHROME", DEFAULT_CHROME)
    out = render_pdf(html, args.out, chrome)

    size = out.stat().st_size
    head = out.read_bytes()[:5]
    ok = head.startswith(b"%PDF") and size > 10_000
    kb = size / 1024
    print(f"{'OK' if ok else 'WARN'}: {out} ({kb:.0f} KB)")
    if not ok:
        print("  small/invalid PDF — likely an error page; check template/data.")
        sys.exit(1)


if __name__ == "__main__":
    main()
