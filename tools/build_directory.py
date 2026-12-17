#!/usr/bin/env python3
"""Rebuild only the name-search page from an existing links.csv.

    python tools/build_directory.py --config configs/ephys2026.json output/ephys2026/links.csv
"""
import argparse, csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import make_certificates as mc

ap = argparse.ArgumentParser()
ap.add_argument("links_csv")
ap.add_argument("--config", default="configs/demo.json")
a = ap.parse_args()
cfg = mc.load_config(mc.resolve(a.config))
with open(a.links_csv, newline="", encoding="utf-8-sig") as f:
    links = list(csv.DictReader(f))
site = os.path.join(mc.out_path(cfg["out_dir"]), "site")
os.makedirs(site, exist_ok=True)
mc.build_directory(cfg, links, site)
print("Wrote", os.path.join(site, "find.html"))
