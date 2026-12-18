"""Loading and checking the settings file (certqr.json)."""
import json
import os
import re
import sys

from PIL import ImageColor

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
CONFIG_NAME = "certqr.json"


class CertqrError(Exception):
    """A problem the user can fix. The CLI prints it without a traceback."""


DEFAULTS = {
    "base_url": None,
    "issuer": "",
    "id_prefix": "CERT",
    "workshop": "",
    "date": "",
    "template": None,
    "name_font": None,
    "name_font_fallback": None,
    "id_font": None,
    "name_center": [1000, 600],
    "name_max_size": 100,
    "name_min_size": 20,
    "name_max_width": 1300,
    "name_color": "#1A1A1A",
    "qr_box": [88, 1112],
    "qr_size": 148,
    "id_pos": [250, 1241],
    "id_size": 24,
    "id_color": "#12633A",
    "extra_text": [],
    "people": None,
    "write_ids": False,
    "pdf_paper": "A4",
    "out_dir": "output",
}
REQUIRED = ("base_url", "template", "name_font", "id_font")
PAIRS = ("name_center", "qr_box", "id_pos")
NUMBERS = ("name_max_size", "name_min_size", "name_max_width", "qr_size", "id_size")
COLORS = ("name_color", "id_color")
PAPER_LONG_SIDE_MM = {"A4": 297.0, "A3": 420.0, "A5": 210.0, "LETTER": 279.4, "LEGAL": 355.6}


def warn(msg):
    print(f"warning: {msg}", file=sys.stderr)


def resolve(p, *bases):
    """Find an input file. Absolute paths are used as they are. Relative paths are
    tried against each base folder in turn, then against the bundled assets (so
    old commands like `--config configs/demo.json` keep working anywhere)."""
    p = os.path.expanduser(p)
    if os.path.isabs(p):
        return p
    for base in (*bases, ASSETS):
        if base:
            cand = os.path.join(base, p)
            if os.path.exists(cand):
                return os.path.abspath(cand)
    return os.path.abspath(os.path.join(bases[0] if bases and bases[0] else os.getcwd(), p))


def resolve_arg(p):
    """A path typed on the command line: current folder first."""
    return resolve(p, os.getcwd())


def resolve_cfg(cfg, p):
    """A path written in the config: config's folder, then current folder."""
    return resolve(p, cfg["_dir"], os.getcwd())


def rel(p):
    """Short path for messages: relative if inside the current folder."""
    try:
        r = os.path.relpath(p)
        return p if r.startswith("..") else r
    except ValueError:                       # different drive on Windows
        return p


def need_file(path, what):
    if not os.path.isfile(path):
        raise CertqrError(f"{what} not found: {path}")
    return path


def find_config(arg=None):
    if arg:
        return need_file(resolve_arg(arg), "Config file")
    here = os.path.join(os.getcwd(), CONFIG_NAME)
    if os.path.isfile(here):
        return here
    raise CertqrError(
        f"No {CONFIG_NAME} in this folder.\n"
        f"  Start a new event:  certqr init myevent && cd myevent\n"
        f"  Or point to one:    certqr <command> --config path/to/{CONFIG_NAME}")


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def load_config(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            raw = json.load(f)
    except json.JSONDecodeError as e:
        raise CertqrError(f"{path} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}.\n"
                          "  Common causes: a missing comma, or a comma after the last item.")
    if not isinstance(raw, dict):
        raise CertqrError(f"{path} must contain a JSON object {{ ... }}.")

    for key in raw:
        if key not in DEFAULTS and not key.startswith(("_", "//")):
            warn(f"unknown setting '{key}' in {os.path.basename(path)} is ignored (typo?)")

    cfg = {**DEFAULTS, **{k: v for k, v in raw.items() if k in DEFAULTS}}
    cfg["_path"] = os.path.abspath(path)
    cfg["_dir"] = os.path.dirname(cfg["_path"])

    missing = [k for k in REQUIRED if not cfg[k]]
    if missing:
        raise CertqrError(f"{os.path.basename(path)} is missing: {', '.join(missing)}")

    for key in PAIRS:
        v = cfg[key]
        if not (isinstance(v, list) and len(v) == 2 and all(_is_number(x) for x in v)):
            raise CertqrError(f"'{key}' must be two numbers [x, y], got {v!r}")
        cfg[key] = [int(round(x)) for x in v]
    for key in NUMBERS:
        if not _is_number(cfg[key]) or cfg[key] <= 0:
            raise CertqrError(f"'{key}' must be a positive number, got {cfg[key]!r}")
        cfg[key] = int(round(cfg[key]))
    for key in COLORS:
        try:
            ImageColor.getrgb(cfg[key])
        except (ValueError, AttributeError):
            raise CertqrError(f"'{key}' is not a colour: {cfg[key]!r}. Use e.g. \"#1B2B44\".")

    prefix = str(cfg["id_prefix"]).strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,25}", prefix):
        raise CertqrError(f"'id_prefix' may only use A-Z, 0-9 and -, up to 26 characters, got {cfg['id_prefix']!r}")
    cfg["id_prefix"] = prefix

    cfg["base_url"] = str(cfg["base_url"]).strip()
    if not cfg["base_url"].endswith("/"):
        cfg["base_url"] += "/"
    if not re.match(r"https?://", cfg["base_url"]):
        warn(f"base_url should start with https:// (got {cfg['base_url']})")

    if not isinstance(cfg["extra_text"], list):
        raise CertqrError("'extra_text' must be a list of { \"text\": ..., \"pos\": [x, y] } items")

    paper = cfg["pdf_paper"]
    if isinstance(paper, str):
        if paper.upper() not in PAPER_LONG_SIDE_MM:
            raise CertqrError(f"'pdf_paper' must be one of {', '.join(PAPER_LONG_SIDE_MM)} "
                              f"or a number of millimetres for the long side, got {paper!r}")
    elif not _is_number(paper) or paper <= 0:
        raise CertqrError(f"'pdf_paper' must be a paper name or millimetres, got {paper!r}")
    return cfg


def paper_long_side_mm(cfg):
    p = cfg["pdf_paper"]
    return PAPER_LONG_SIDE_MM[p.upper()] if isinstance(p, str) else float(p)


def is_placeholder_url(cfg):
    return "example.org" in cfg["base_url"] or "example.com" in cfg["base_url"]
