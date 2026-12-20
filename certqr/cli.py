"""certqr command line.

    certqr init myevent        start a new event folder
    certqr preview             one certificate with a position grid
    certqr make [--pdf]        all certificates + the website
    certqr serve               try the website on this computer
    certqr list [text]         look up issued certificates
    certqr import-ids FILE     reuse IDs from an old links.csv
    certqr gui                 the same tool in a window (point and click)
"""
import argparse
import datetime
import functools
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import webbrowser

from . import __version__, build, site
from .config import (ASSETS, CONFIG_NAME, CertqrError, find_config, load_config, rel, resolve_arg,
                     resolve_cfg)
from .people import PeopleList
from .render import Renderer

SAMPLE_NAME = "Alexandria Montgomery-Featherstonehaugh"


def _config(args):
    return load_config(find_config(args.config))


def _people_path(cfg, arg, required=True):
    if arg:
        return resolve_arg(arg)
    if cfg["people"]:
        return resolve_cfg(cfg, cfg["people"])
    if required:
        raise CertqrError("Which list of people? Give the file, e.g. `certqr make people.csv`, "
                          "or set \"people\" in the config.")
    return None


# ---- init -------------------------------------------------------------------
def cmd_init(args):
    folder = os.path.abspath(args.folder)
    cfg_path = os.path.join(folder, CONFIG_NAME)
    if os.path.exists(cfg_path) and not args.force:
        raise CertqrError(f"{rel(cfg_path)} already exists. Use --force to overwrite it.")
    os.makedirs(os.path.join(folder, "fonts"), exist_ok=True)

    def copy_new(src, dst):                  # never overwrite the user's own files
        if not os.path.exists(dst):
            shutil.copyfile(src, dst)

    copy_new(os.path.join(ASSETS, "examples", "template.png"), os.path.join(folder, "template.png"))
    for fn in os.listdir(os.path.join(ASSETS, "fonts")):
        copy_new(os.path.join(ASSETS, "fonts", fn), os.path.join(folder, "fonts", fn))

    with open(os.path.join(ASSETS, "configs", "demo.json"), encoding="utf-8") as f:
        demo = json.load(f)
    layout = ("name_center", "name_max_size", "name_max_width", "name_color",
              "qr_box", "qr_size", "id_pos", "id_size", "id_color")
    cfg = {
        "//": "All settings: https://github.com/abdihere/certificate-qr-generator#settings",
        "base_url": "https://example.org/certificates/myevent/",
        "issuer": "Your organisation",
        "workshop": "Name of the course or event",
        "date": datetime.date.today().isoformat(),
        "id_prefix": "CERT",
        "people": "people.csv",
        "write_ids": True,
        "template": "template.png",
        "name_font": "fonts/GreatVibes-Regular.ttf",
        "id_font": "fonts/JetBrainsMono-Medium.ttf",
        **{k: demo[k] for k in layout},
        "pdf_paper": "A4",
        "out_dir": "output",
    }
    text = json.dumps(cfg, indent=2, ensure_ascii=False)
    text = re.sub(r"\[\s+(-?\d+),\s+(-?\d+)\s+\]", r"[\1, \2]", text)   # [x, y] on one line
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    people = os.path.join(folder, "people.csv")
    if not os.path.exists(people):
        with open(people, "w", encoding="utf-8", newline="") as f:
            f.write("name\nAda Lovelace\nGrace Hopper\nKatherine Johnson\n")

    where = rel(folder)
    print(f"Created {where}{os.sep}")
    print(f"  {CONFIG_NAME}   settings: website address, texts, positions")
    print("  people.csv    the names, one per line (edit this)")
    print("  template.png  an example blank certificate (replace with your own)")
    print("  fonts/        example fonts (free to use)")
    print("\nNext:")
    if where != ".":
        print(f"  cd {where}")
    print("  certqr preview    check where the name, QR code and ID land")
    print("  certqr make       make all certificates and the website")
    print("  certqr serve      try the website on this computer")


# ---- preview ----------------------------------------------------------------
def cmd_preview(args):
    cfg = _config(args)
    renderer = Renderer(cfg)
    name, fields = args.name, {}
    if not name:
        path = _people_path(cfg, args.people, required=False)
        if path and os.path.isfile(path):
            entries = [p for _, p in PeopleList(path).entries()]
            if entries:
                fields = max(entries, key=lambda p: len(p["name"]))   # the hardest one to fit
                name = fields["name"]
        name = name or SAMPLE_NAME
    rec = {"id": f"{cfg['id_prefix']}-K7QD-3MXA", "name": name,
           "workshop": fields.get("workshop") or cfg["workshop"], "date": fields.get("date") or cfg["date"],
           "issuer": cfg["issuer"]}
    img = renderer.preview(rec, fields, guides=not args.clean)
    dest = os.path.abspath(args.output) if args.output else build.Paths(cfg).preview
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    img.save(dest)
    w, h = img.size
    print(f"Preview of \"{name}\" ({w}x{h} px): {rel(dest)}")
    if not args.clean:
        print("Red = name area, blue = QR code, green = ID baseline, orange = extra text.\n"
              "Grid numbers are pixels. Change the positions in the config and run preview again.")
    if args.open:
        _open(dest)


def _open(path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)                               # noqa: S606
        else:
            import subprocess
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        print("(could not open it automatically)")


# ---- make -------------------------------------------------------------------
def cmd_make(args):
    cfg = _config(args)
    build.make(cfg, _people_path(cfg, args.people), dry_run=args.dry_run, prune=args.prune, pdf=args.pdf)


# ---- serve ------------------------------------------------------------------
class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _lan_ip():
    """This computer's address on the local network (no packets are sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def cmd_serve(args):
    cfg = _config(args)
    site_dir = build.Paths(cfg).site
    if not os.path.isfile(os.path.join(site_dir, "index.html")):
        raise CertqrError(f"Nothing to serve yet in {rel(site_dir)}. Run `certqr make` first.")
    handler = functools.partial(_QuietHandler, directory=site_dir)
    httpd = None
    for port in range(args.port, args.port + 20):
        try:
            httpd = http.server.ThreadingHTTPServer((args.host, port), handler)
            break
        except OSError:
            continue
    if httpd is None:
        raise CertqrError(f"No free port between {args.port} and {args.port + 19}.")
    port = httpd.server_address[1]
    host = args.host
    if host in ("0.0.0.0", ""):
        host = _lan_ip() or "localhost"
    elif host == "127.0.0.1":
        host = "localhost"
    base = f"http://{host}:{port}/"
    recs = site.load_records(os.path.join(site_dir, "certs"))
    print(f"Serving {rel(site_dir)}")
    print(f"  Find page:     {base}find.html")
    if recs:
        print(f"  Verification:  {base}?id={next(iter(recs))}")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        httpd.server_close()


# ---- gui --------------------------------------------------------------------
APP_BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave",
                "brave-browser", "microsoft-edge", "microsoft-edge-stable", "vivaldi")
MAC_BROWSERS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")


def _open_app_window(url):
    """A Chromium-family browser in --app mode gives a plain window without tabs or
    address bar; otherwise fall back to the default browser."""
    candidates = [shutil.which(b) for b in APP_BROWSERS] + [p for p in MAC_BROWSERS if os.path.exists(p)]
    for exe in filter(None, candidates):
        try:
            subprocess.Popen([exe, f"--app={url}", "--new-window"], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return
        except OSError:
            continue
    webbrowser.open(url)


def cmd_gui(args):
    web = os.path.join(ASSETS, "web")
    if not os.path.isfile(os.path.join(web, "index.html")):
        raise CertqrError("The web tool is missing from this install. Reinstall certqr.")
    handler = functools.partial(_QuietHandler, directory=web)
    httpd = None
    ports = [args.port] if args.port == 0 else range(args.port, args.port + 20)
    for port in ports:
        try:
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
            break
        except OSError:
            continue
    if httpd is None:
        raise CertqrError(f"No free port between {args.port} and {args.port + 19}.")
    url = f"http://localhost:{httpd.server_address[1]}/"
    print(f"Certificate tool: {url}", flush=True)
    print("Your work stays in this browser on this computer. Press Ctrl+C here to stop.", flush=True)
    if not args.no_browser:
        _open_app_window(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        httpd.server_close()


# ---- list -------------------------------------------------------------------
def cmd_list(args):
    cfg = _config(args)
    recs = site.load_records(build.Paths(cfg).certs)
    if not recs:
        print("No certificates issued yet. Run `certqr make`.")
        return
    q = " ".join(args.query).casefold()
    hits = sorted((r for r in recs.values()
                   if not q or all(w in (r["name"] + " " + r["id"]).casefold() for w in q.split())),
                  key=lambda r: r["name"].casefold())
    if not hits:
        print(f"Nothing matches '{q}'.")
        return
    width = max(len(r["id"]) for r in hits)
    for r in hits:
        print(f"{r['id']:<{width}}  {r['name']}")
        if args.links:
            print(f"{'':<{width}}  {cfg['base_url']}?id={r['id']}")
    print(f"{len(hits)} of {len(recs)} certificates")


# ---- import-ids -------------------------------------------------------------
def cmd_import(args):
    cfg = _config(args)
    build.import_ids(cfg, resolve_arg(args.file))


# ---- argument parsing -------------------------------------------------------
def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-c", "--config", metavar="FILE",
                        help=f"settings file (default: {CONFIG_NAME} in this folder)")

    ap = argparse.ArgumentParser(
        prog="certqr",
        description="Certificates with a unique ID and QR code, plus a static verification website.",
        epilog="Start here:  certqr gui   (point and click)   or   certqr init myevent && cd myevent && certqr make")
    ap.add_argument("--version", action="version", version=f"certqr {__version__}")
    sub = ap.add_subparsers(dest="command", metavar="command")

    p = sub.add_parser("init", help="start a new event folder with a config, list and example template")
    p.add_argument("folder", nargs="?", default=".", help="folder to create (default: this folder)")
    p.add_argument("--force", action="store_true",
                   help=f"overwrite an existing {CONFIG_NAME} (other files are never overwritten)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("preview", parents=[common],
                       help="draw one certificate with a pixel grid, to set positions")
    p.add_argument("people", nargs="?", help="list of people (default: \"people\" in the config)")
    p.add_argument("--name", help="name to draw (default: the longest name in the list)")
    p.add_argument("--clean", action="store_true", help="no grid or guides, just the certificate")
    p.add_argument("-o", "--output", metavar="FILE", help="where to save it (default: <out_dir>/preview.png)")
    p.add_argument("--open", action="store_true", help="open the image when done")
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser("make", parents=[common], help="make every certificate and the website")
    p.add_argument("people", nargs="?", help="CSV or .xlsx with a 'name' column (default: \"people\" in the config)")
    p.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    p.add_argument("--prune", action="store_true",
                   help="delete certificates of people no longer in the list (their QR codes stop verifying)")
    p.add_argument("--pdf", action="store_true", help="also make PDFs: one per person and one to print them all")
    p.set_defaults(func=cmd_make)

    p = sub.add_parser("serve", parents=[common], help="open the website on this computer to check it")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to test from a phone on the same Wi-Fi")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("list", parents=[common], help="list issued certificates, or search by name or ID")
    p.add_argument("query", nargs="*", help="part of a name or ID")
    p.add_argument("--links", action="store_true", help="also print each verification link")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("gui", help="open the point-and-click tool in a window (runs on this computer only)")
    p.add_argument("--port", type=int, default=8740,
                   help="local port (default 8740; keep it the same so your work is remembered)")
    p.add_argument("--no-browser", action="store_true", help="only start it; open the printed address yourself")
    p.set_defaults(func=cmd_gui)

    p = sub.add_parser("import-ids", parents=[common],
                       help="reuse IDs from an old links.csv / people.csv (if site/certs was lost)")
    p.add_argument("file", help="a links.csv or people.csv that has 'name' and 'id' columns")
    p.set_defaults(func=cmd_import)
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):           # names in any script, even on old consoles
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass
    ap = parser()
    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 1
    try:
        args.func(args)
    except CertqrError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
    return 0


if __name__ == "__main__":
    main()
