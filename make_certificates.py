#!/usr/bin/env python3
"""
certificate-qr-generator
Batch-make certificate images, each with a unique ID and a QR code that opens
a verification page on your own website.

    python make_certificates.py --config configs/demo.json examples/people.csv

Output (inside "out_dir" from the config):
    images/<Name>.png         one image per person (for emailing / printing)
    links.csv                 name, ID, verification link, image link
    site/index.html           verification page  -> upload to base_url
    site/find.html            searchable list of names -> hand out base_url + find.html
    site/certs/<ID>.json      one record per certificate -> upload too
    site/certs/<ID>.png       the certificate image shown on the page -> upload too

Re-running is safe: a person who already has an ID keeps it, so QR codes you
have already handed out keep working. Do not delete site/certs.
"""
import argparse
import csv
import json
import os
import re
import secrets
import shutil
import sys

import qrcode
from PIL import Image, ImageDraw, ImageFont

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O/1/I/L lookalikes
HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    "base_url": None, "issuer": "", "id_prefix": "CERT",
    "workshop": "", "date": "",
    "template": None, "name_font": None, "id_font": None,
    "name_center": [1000, 600], "name_max_size": 100, "name_max_width": 1300,
    "name_color": "#1A1A1A",
    "qr_box": [88, 1112], "qr_size": 148,
    "id_pos": [250, 1241], "id_size": 24, "id_color": "#12633A",
    "out_dir": "output",
}


def load_config(path_):
    with open(path_, encoding="utf-8") as f:
        cfg = {**DEFAULTS, **json.load(f)}
    for key in ("base_url", "template", "name_font", "id_font"):
        if not cfg[key]:
            sys.exit(f"Config is missing '{key}'.")
    if not cfg["base_url"].endswith("/"):
        cfg["base_url"] += "/"
    return cfg


def resolve(p):
    """Find an input file. Relative paths are tried in the current folder first,
    then in the repo folder (so bundled fonts/configs also work via `nix run`)."""
    if os.path.isabs(p):
        return p
    here_cwd = os.path.abspath(p)
    if os.path.exists(here_cwd):
        return here_cwd
    return os.path.join(HERE, p)


def out_path(p):
    """Output folders are always relative to the current folder."""
    return os.path.abspath(p)


def need_file(p, what):
    if not os.path.isfile(p):
        sys.exit(f"{what} not found: {p}")
    return p


def safe_name(t):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", t).strip("_") or "person"


def new_id(prefix, used):
    while True:
        part = lambda: "".join(secrets.choice(ALPHABET) for _ in range(4))
        cid = f"{prefix}-{part()}-{part()}"
        if cid not in used:
            return cid


def load_existing(certs_dir):
    found = {}
    if os.path.isdir(certs_dir):
        for fn in os.listdir(certs_dir):
            if fn.endswith(".json"):
                with open(os.path.join(certs_dir, fn), encoding="utf-8") as f:
                    r = json.load(f)
                found[(r["name"], r["workshop"], r["date"])] = r["id"]
    return found


def make_qr(url, size):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
    qr.add_data(url)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)
    cell = max(1, size // n)          # whole pixels per module = crisp edges
    img = Image.new("RGB", (n * cell, n * cell), "white")
    d = ImageDraw.Draw(img)
    for r, row in enumerate(m):
        for c, on in enumerate(row):
            if on:
                d.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1],
                            fill="black")
    return img


def draw_cert(cfg, rec, template, name_font_path, id_font):
    img = template.copy()
    d = ImageDraw.Draw(img)

    size = cfg["name_max_size"]
    while True:
        f = ImageFont.truetype(name_font_path, size)
        if d.textlength(rec["name"], font=f) <= cfg["name_max_width"] or size <= 20:
            break
        size -= 2
    d.text(tuple(cfg["name_center"]), rec["name"], font=f,
           fill=cfg["name_color"], anchor="mm")

    qr = make_qr(f"{cfg['base_url']}?id={rec['id']}", cfg["qr_size"])
    qx, qy = cfg["qr_box"]
    pad = 4
    d.rectangle([qx - pad, qy - pad, qx + qr.width + pad, qy + qr.height + pad],
                fill="white")
    img.paste(qr, (qx, qy))

    d.text(tuple(cfg["id_pos"]), rec["id"], font=id_font,
           fill=cfg["id_color"], anchor="ls")     # anchor = left end of baseline
    return img


def build_directory(cfg, links, site_dir):
    """Write site/find.html: a searchable list of names with their links."""
    with open(os.path.join(HERE, "verify", "find.html"), encoding="utf-8") as f:
        page = f.read()
    data = {"title": cfg["workshop"], "issuer": cfg["issuer"],
            "people": [{"n": l["name"], "i": l["id"]} for l in links]}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    marker = '/*__DATA__*/ {"title":"","issuer":"","people":[]}'
    if marker not in page:
        sys.exit("verify/find.html is missing its data marker.")
    with open(os.path.join(site_dir, "find.html"), "w", encoding="utf-8") as f:
        f.write(page.replace(marker, blob))


def main():
    ap = argparse.ArgumentParser(description="Make certificate images with QR + ID.")
    ap.add_argument("csv", help="CSV with a 'name' column (workshop, date optional)")
    ap.add_argument("--config", default="configs/demo.json", help="config JSON")
    args = ap.parse_args()

    cfg = load_config(resolve(args.config))
    out = out_path(cfg["out_dir"])
    site_dir = os.path.join(out, "site")
    certs_dir = os.path.join(site_dir, "certs")
    img_dir = os.path.join(out, "images")

    with open(resolve(args.csv), newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("name") or "").strip()]
    if not rows:
        sys.exit("No rows found. The CSV needs a 'name' column.")

    name_font_path = need_file(resolve(cfg["name_font"]), "Name font")
    id_font = ImageFont.truetype(need_file(resolve(cfg["id_font"]), "ID font"),
                                 cfg["id_size"])
    template = Image.open(need_file(resolve(cfg["template"]), "Template")).convert("RGB")

    os.makedirs(certs_dir, exist_ok=True)
    os.makedirs(img_dir, exist_ok=True)
    existing = load_existing(certs_dir)
    used = set(existing.values())

    links = []
    done = set()
    used_files = set()
    for r in rows:
        name = " ".join(r["name"].split())
        workshop = (r.get("workshop") or "").strip() or cfg["workshop"]
        date = (r.get("date") or "").strip() or cfg["date"]
        key = (name, workshop, date)
        if key in done:
            print(f"Skipping duplicate row: {name}")
            continue
        done.add(key)
        if key not in existing:
            existing[key] = new_id(cfg["id_prefix"], used)
            used.add(existing[key])
        cid = existing[key]
        rec = {"id": cid, "name": name, "workshop": workshop,
               "date": date, "issuer": cfg["issuer"], "image": cid + ".png"}
        with open(os.path.join(certs_dir, cid + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=2)

        fname = safe_name(name)
        if fname in used_files:
            fname += "_" + cid
        used_files.add(fname)
        cert_img = draw_cert(cfg, rec, template, name_font_path, id_font)
        cert_img.save(os.path.join(img_dir, fname + ".png"), optimize=True)
        cert_img.save(os.path.join(certs_dir, rec["image"]), optimize=True)  # shown on the page

        links.append({"name": name, "id": cid,
                      "verify_link": f"{cfg['base_url']}?id={cid}",
                      "image_link": f"{cfg['base_url']}certs/{rec['image']}",
                      "file": fname + ".png"})

    # list of everyone with their links (utf-8-sig so Excel reads names correctly)
    with open(os.path.join(out, "links.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["name", "id", "verify_link", "image_link", "file"])
        w.writeheader()
        w.writerows(links)

    # verify page fetches "certs/<ID>.json" relatively, so both live in one folder
    shutil.copy(os.path.join(HERE, "verify", "index.html"),
                os.path.join(site_dir, "index.html"))
    build_directory(cfg, links, site_dir)
    print(f"Made {len(links)} certificates in {img_dir}")
    print(f"Links list: {os.path.join(out, 'links.csv')}")
    print(f"Upload everything in {site_dir} to {cfg['base_url']}")


if __name__ == "__main__":
    main()
