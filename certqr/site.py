"""The static website: verification page, find-your-name page and certificate records."""
import json
import os
import shutil

from .config import ASSETS, CertqrError, warn

VERIFY_DIR = os.path.join(ASSETS, "verify")
DATA_MARKER = '/*__DATA__*/ {"title":"","issuer":"","people":[]}'


def load_records(certs_dir):
    """Every certificate already issued: {id: record}."""
    recs = {}
    if os.path.isdir(certs_dir):
        for fn in sorted(os.listdir(certs_dir)):
            if not fn.endswith(".json"):
                continue
            try:
                with open(os.path.join(certs_dir, fn), encoding="utf-8") as f:
                    r = json.load(f)
                recs[r["id"]] = r
            except (OSError, ValueError, KeyError, TypeError):
                warn(f"skipping unreadable record {fn}")
    return recs


def write_record(certs_dir, rec):
    with open(os.path.join(certs_dir, rec["id"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)


def write_pages(cfg, site_dir, links):
    """Copy the verification page and build find.html with the names inside it."""
    os.makedirs(site_dir, exist_ok=True)
    shutil.copyfile(os.path.join(VERIFY_DIR, "index.html"), os.path.join(site_dir, "index.html"))
    with open(os.path.join(VERIFY_DIR, "find.html"), encoding="utf-8") as f:
        page = f.read()
    if DATA_MARKER not in page:
        raise CertqrError("find.html template is missing its data marker.")
    data = {"title": cfg["workshop"], "issuer": cfg["issuer"],
            "people": [{"n": l["name"], "i": l["id"]} for l in links]}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(site_dir, "find.html"), "w", encoding="utf-8") as f:
        f.write(page.replace(DATA_MARKER, blob))
