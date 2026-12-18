"""Deciding everyone's certificate ID and writing all the output files."""
import csv
import os
import re
import secrets
import shutil
import sys

from . import site
from .config import ASSETS, CONFIG_NAME, CertqrError, is_placeholder_url, paper_long_side_mm, rel, warn
from .pdf import PdfWriter
from .people import PeopleList
from .render import Renderer, jpeg_bytes

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O/1/I/L lookalikes
ID_RE = re.compile(r"^[A-Z0-9-]{6,40}$")      # same rule the verification page uses


class Paths:
    def __init__(self, cfg):
        self.out = os.path.abspath(os.path.expanduser(cfg["out_dir"]))
        self.site = os.path.join(self.out, "site")
        self.certs = os.path.join(self.site, "certs")
        self.images = os.path.join(self.out, "images")
        self.pdf = os.path.join(self.out, "pdf")
        self.links = os.path.join(self.out, "links.csv")
        self.people = os.path.join(self.out, "people.csv")
        self.preview = os.path.join(self.out, "preview.png")


def new_id(prefix, used):
    part = lambda: "".join(secrets.choice(ALPHABET) for _ in range(4))
    while True:
        cid = f"{prefix}-{part()}-{part()}"
        if cid not in used:
            return cid


def safe_name(text, limit=80):
    """A file name that keeps letters of any language but drops path/shell trouble."""
    s = re.sub(r"[^\w.-]+", "_", text).strip("._")
    return s[:limit].rstrip("._") or "person"


def config_flag(cfg):
    """' --config X' when the config isn't the default certqr.json in this folder."""
    path = cfg["_path"]
    if path == os.path.join(os.getcwd(), CONFIG_NAME):
        return ""
    if path.startswith(ASSETS + os.sep):
        path = os.path.relpath(path, ASSETS)
    else:
        path = rel(path)
    return f" --config {path}"


def make_plan(cfg, people, records):
    """Match every row to an issued certificate or a new ID.
    Returns (items, removed, duplicates)."""
    by_key = {(r.get("name"), r.get("workshop"), r.get("date")): i for i, r in records.items()}
    used, seen = set(records), set()
    items, dups = [], []
    for n, p in people.entries():
        name = p["name"]
        workshop = p["workshop"] or cfg["workshop"]
        date = p["date"] or cfg["date"]
        key = (name, workshop, date)
        if p["id"]:
            if not ID_RE.match(p["id"]):
                raise CertqrError(f"{os.path.basename(people.path)}, line {people.line(n)}: bad id "
                                  f"'{p['id']}' for {name}. IDs use 6-40 characters: A-Z, 0-9 and -.")
            cid = p["id"]
        else:
            cid = by_key.get(key) or new_id(cfg["id_prefix"], used)
        if cid in seen:
            dups.append((n, name, cid))
            continue
        seen.add(cid)
        used.add(cid)
        by_key[key] = cid
        old = records.get(cid)
        if old is None:
            status = "new"
        elif (old.get("name"), old.get("workshop"), old.get("date")) != key:
            status = "changed"
        else:
            status = "same"
        items.append({"id": cid, "name": name, "workshop": workshop, "date": date,
                      "status": status, "old": old, "row": n, "fields": p})
    removed = [records[i] for i in records if i not in seen]
    return items, removed, dups


def report(items, removed, dups, prune, people, out=print):
    new = [p for p in items if p["status"] == "new"]
    changed = [p for p in items if p["status"] == "changed"]
    same = len(items) - len(new) - len(changed)
    out(f"{len(items)} people: {len(new)} new, {len(changed)} changed, {same} unchanged, "
        f"{len(removed)} no longer in the list")
    for p in new:
        out(f"  + {p['name']}  ({p['id']})")
    for p in changed:
        o = p["old"]
        what = f"{o['name']} -> {p['name']}" if o["name"] != p["name"] else p["name"]
        out(f"  ~ {what}  ({p['id']}, same QR code)")
    for o in removed:
        out(f"  - {o['name']}  ({o['id']}){'  REVOKED' if prune else ''}")
    for n, name, cid in dups:
        out(f"  ! line {people.line(n)}: {name} is a duplicate of {cid}, skipped")
    if removed and not prune:
        out("    Removed people's certificates stay online and still verify; they are only left out\n"
            "    of find.html and links.csv. To revoke them, run again with --prune.\n"
            "    To rename someone instead, keep their id in the list.")


def make(cfg, people_path, dry_run=False, prune=False, pdf=False, out=print):
    paths = Paths(cfg)
    people = PeopleList(people_path)
    records = site.load_records(paths.certs)
    items, removed, dups = make_plan(cfg, people, records)
    if not items:
        raise CertqrError(f"No names found in {people_path}.")
    report(items, removed, dups, prune, people, out)
    if is_placeholder_url(cfg):
        warn(f"base_url is still the example address ({cfg['base_url']}). The QR codes will point "
             "there. Put your own website folder in the config before handing certificates out.")
    if dry_run:
        out("Dry run: nothing written.")
        return {"items": items, "removed": removed, "written": False}

    renderer = Renderer(cfg)
    for d in (paths.certs, paths.images):
        os.makedirs(d, exist_ok=True)
    for fn in os.listdir(paths.images):                 # images/ is rebuilt every run
        if fn.lower().endswith(".png"):
            os.remove(os.path.join(paths.images, fn))
    book = None
    if pdf:
        os.makedirs(paths.pdf, exist_ok=True)
        for fn in os.listdir(paths.pdf):
            if fn.lower().endswith(".pdf"):
                os.remove(os.path.join(paths.pdf, fn))
        book = PdfWriter(os.path.join(paths.pdf, "all-certificates.pdf"), paper_long_side_mm(cfg))

    tty = sys.stdout.isatty()
    links, used_files = [], set()
    try:
        for k, p in enumerate(items, 1):
            if tty:
                print(f"\r  drawing {k}/{len(items)}", end="", flush=True)
            cid = p["id"]
            rec = {"id": cid, "name": p["name"], "workshop": p["workshop"], "date": p["date"],
                   "issuer": cfg["issuer"], "image": cid + ".png"}
            site.write_record(paths.certs, rec)

            fname = safe_name(p["name"])
            if fname.lower() in used_files:
                fname += "_" + cid
            used_files.add(fname.lower())
            img = renderer.render(rec, p["fields"])
            img_path = os.path.join(paths.images, fname + ".png")
            img.save(img_path)
            shutil.copyfile(img_path, os.path.join(paths.certs, rec["image"]))  # shown on the page
            if book:
                data = jpeg_bytes(img)
                book.add_jpeg(data, *img.size)
                with PdfWriter(os.path.join(paths.pdf, fname + ".pdf"), paper_long_side_mm(cfg)) as one:
                    one.add_jpeg(data, *img.size)

            links.append({"name": p["name"], "id": cid,
                          "verify_link": f"{cfg['base_url']}?id={cid}",
                          "image_link": f"{cfg['base_url']}certs/{rec['image']}",
                          "file": fname + ".png"})
    finally:
        if tty:
            print("\r" + " " * 40 + "\r", end="")
        if book:
            book.close()

    if prune:
        for o in removed:
            for ext in (".json", ".png"):
                fp = os.path.join(paths.certs, o["id"] + ext)
                if os.path.exists(fp):
                    os.remove(fp)

    # links.csv: links for everyone (utf-8-sig so Excel reads names correctly)
    with open(paths.links, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["name", "id", "verify_link", "image_link", "file"])
        w.writeheader()
        w.writerows(links)

    saved_back = False
    if cfg["write_ids"] and not os.path.abspath(people.path).startswith(ASSETS + os.sep):
        saved_back = people.write_ids({p["row"]: p["id"] for p in items})
    keep_list = not cfg["write_ids"] or people.kind != "csv"
    if keep_list:
        # people.csv: an editable master list with every id filled in
        with open(paths.people, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["name", "workshop", "date", "id"])
            for p in items:
                w.writerow([p["name"],
                            "" if p["workshop"] == cfg["workshop"] else p["workshop"],
                            "" if p["date"] == cfg["date"] else p["date"],
                            p["id"]])

    site.write_pages(cfg, paths.site, links)

    out(f"\nMade {len(links)} certificates.")
    out(f"  {rel(paths.images)}/  one image per person (to email or print)")
    if pdf:
        out(f"  {rel(paths.pdf)}/  one PDF per person + all-certificates.pdf for printing")
    out(f"  {rel(paths.links)}  name, ID and links (for a mail merge; keep private)")
    if saved_back:
        out(f"  {rel(people.path)}  IDs saved in the 'id' column. Keep them when you edit names.")
    if keep_list:
        out(f"  {rel(paths.people)}  the list with IDs: edit it and run again with it")
    out(f"  {rel(paths.site)}/  upload everything in it to {cfg['base_url']}")
    out(f"Check the pages on your computer first: certqr serve{config_flag(cfg)}")
    return {"items": items, "removed": removed, "written": True, "links": links}


def import_ids(cfg, list_path, out=print):
    """Recreate site/certs/<ID>.json from an old links.csv or people.csv, so IDs
    already handed out are reused by the next `make`."""
    paths = Paths(cfg)
    people = PeopleList(list_path)
    if "id" not in people.col:
        raise CertqrError(f"{os.path.basename(list_path)} has no 'id' column, so there are no IDs to import.")
    os.makedirs(paths.certs, exist_ok=True)
    n = skipped = 0
    for row, p in people.entries():
        if not p["id"]:
            skipped += 1
            continue
        if not ID_RE.match(p["id"]):
            raise CertqrError(f"line {people.line(row)}: bad id '{p['id']}'")
        site.write_record(paths.certs, {
            "id": p["id"], "name": p["name"],
            "workshop": p["workshop"] or cfg["workshop"], "date": p["date"] or cfg["date"],
            "issuer": cfg["issuer"], "image": p["id"] + ".png"})
        n += 1
    out(f"Imported {n} IDs into {paths.certs}" + (f" ({skipped} rows had no id)" if skipped else ""))
    out("Now run `certqr make` with your full list; those people keep their IDs and QR codes.")
    return n
