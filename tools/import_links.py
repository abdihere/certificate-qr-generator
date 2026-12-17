#!/usr/bin/env python3
"""Keep IDs you already handed out. Reads an existing links.csv and recreates
site/certs/<ID>.json for it, so the next run of make_certificates.py reuses
those IDs instead of making new ones.

    python tools/import_links.py --config configs/ephys2026.json private/links.csv

Run this BEFORE make_certificates.py, once, if you generated certificates
earlier and no longer have the old output/.../site/certs folder.
"""
import argparse, csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import make_certificates as mc

ap = argparse.ArgumentParser()
ap.add_argument("links_csv")
ap.add_argument("--config", default="configs/demo.json")
a = ap.parse_args()
cfg = mc.load_config(mc.resolve(a.config))
certs = os.path.join(mc.out_path(cfg["out_dir"]), "site", "certs")
os.makedirs(certs, exist_ok=True)
n = 0
with open(a.links_csv, newline="", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        rec = {"id": r["id"].strip(), "name": " ".join(r["name"].split()),
               "workshop": cfg["workshop"], "date": cfg["date"],
               "issuer": cfg["issuer"], "image": r["id"].strip() + ".png"}
        with open(os.path.join(certs, rec["id"] + ".json"), "w", encoding="utf-8") as g:
            json.dump(rec, g, ensure_ascii=False, indent=2)
        n += 1
print(f"Imported {n} IDs into {certs}")
