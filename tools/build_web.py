#!/usr/bin/env python3
"""Build the web tool into one self-contained HTML file.

    python tools/build_web.py           # writes certqr/assets/web/index.html
    python tools/build_web.py --check   # exit 1 if that file is out of date

The source is web/app.html. The build inlines the QR library (web/vendor/),
the demo template, the two bundled fonts and the verification pages, so the
result works offline, from `certqr gui`, GitHub Pages or a claude.ai page.
"""
import base64
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "certqr", "assets")
OUT = os.path.join(ASSETS, "web", "index.html")
FONTS = ("GreatVibes-Regular.ttf", "JetBrainsMono-Medium.ttf")


def _read(*parts, mode="r"):
    with open(os.path.join(*parts), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def _b64(*parts):
    return base64.b64encode(_read(*parts, mode="rb")).decode("ascii")


def build():
    src = _read(ROOT, "web", "app.html")
    version = re.search(r'__version__ = "([^"]+)"', _read(ROOT, "certqr", "__init__.py")).group(1)
    assets = {
        "version": version,
        "template": _b64(ASSETS, "examples", "template.png"),
        "fonts": {name: _b64(ASSETS, "fonts", name) for name in FONTS},
        "verify_index": _read(ASSETS, "verify", "index.html"),
        "verify_find": _read(ASSETS, "verify", "find.html"),
        "demo": json.loads(_read(ASSETS, "configs", "demo.json")),
    }
    blob = json.dumps(assets, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    qr = _read(ROOT, "web", "vendor", "qrcode.js")
    for marker in ("<!--@QRCODE-->", "/*@ASSETS*/"):
        if src.count(marker) != 1:
            raise SystemExit(f"web/app.html must contain {marker} exactly once")
    return (src.replace("<!--@QRCODE-->", "<script>\n" + qr.strip() + "\n</script>")
               .replace("/*@ASSETS*/", "window.CQ_ASSETS = " + blob + ";"))


def main(argv):
    html = build()
    if "--check" in argv:
        current = _read(OUT) if os.path.exists(OUT) else ""
        if current != html:
            print("certqr/assets/web/index.html is out of date: run python tools/build_web.py")
            return 1
        print("web tool is up to date")
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(html.encode()) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
