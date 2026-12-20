import csv
import json
import os
import subprocess
import sys

import pytest
from PIL import Image

from certqr.cli import main
from certqr.people import PeopleList

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def event(tmp_path, monkeypatch):
    """A fresh `certqr init` folder, as the current directory."""
    monkeypatch.chdir(tmp_path)
    main(["init", "ev"])
    monkeypatch.chdir(tmp_path / "ev")
    return tmp_path / "ev"


def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def ids(path):
    return {r["name"]: r["id"] for r in rows(path)}


def certs(folder):
    return sorted(f[:-5] for f in os.listdir(folder / "output/site/certs") if f.endswith(".json"))


def test_init_creates_a_working_folder(event):
    for f in ("certqr.json", "people.csv", "template.png", "fonts/GreatVibes-Regular.ttf"):
        assert (event / f).is_file()
    cfg = json.loads((event / "certqr.json").read_text())
    assert cfg["write_ids"] is True and cfg["people"] == "people.csv"


def test_init_refuses_to_overwrite(event):
    with pytest.raises(SystemExit):
        main(["init", "."])
    main(["init", ".", "--force"])          # allowed, and keeps people.csv
    assert "Ada Lovelace" in (event / "people.csv").read_text()


def test_make_writes_everything_and_saves_ids(event):
    main(["make"])
    out = event / "output"
    assert len(os.listdir(out / "images")) == 3
    assert len(certs(event)) == 3
    for f in ("links.csv", "site/index.html", "site/find.html"):
        assert (out / f).is_file()
    saved = ids(event / "people.csv")
    assert all(saved.values()) and len(set(saved.values())) == 3
    assert ids(out / "links.csv") == saved
    find = (out / "site/find.html").read_text(encoding="utf-8")
    assert "Grace Hopper" in find and "/*__DATA__*/" not in find.split("var DATA =")[1][:20]


def test_rerun_keeps_ids_and_does_not_touch_list(event):
    main(["make"])
    before = (event / "people.csv").read_bytes()
    main(["make"])
    assert (event / "people.csv").read_bytes() == before


def test_rename_keeps_id_and_prune_revokes(event):
    main(["make"])
    saved = ids(event / "people.csv")
    text = (event / "people.csv").read_text()
    text = text.replace("Ada Lovelace", "Ada King Lovelace")
    text = "\n".join(l for l in text.splitlines() if not l.startswith("Grace Hopper")) + "\nNew Person,\n"
    (event / "people.csv").write_text(text)

    main(["make", "--dry-run"])
    assert len(certs(event)) == 3                         # dry run writes nothing

    main(["make"])
    now = ids(event / "people.csv")
    assert now["Ada King Lovelace"] == saved["Ada Lovelace"]
    assert saved["Grace Hopper"] in certs(event)          # removed but still verifies
    assert "Grace Hopper" not in ids(event / "output/links.csv")

    main(["make", "--prune"])
    assert saved["Grace Hopper"] not in certs(event)
    assert len(certs(event)) == 3


def test_pdf_output(event):
    main(["make", "--pdf"])
    pdf = event / "output/pdf/all-certificates.pdf"
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
    assert data.count(b"/Type /Page ") == 3
    assert len([f for f in os.listdir(event / "output/pdf")]) == 4


def test_preview(event):
    main(["preview", "--name", "Someone With A Very Long Name Indeed"])
    img = Image.open(event / "output/preview.png")
    assert img.size == Image.open(event / "template.png").size


def test_semicolon_csv_with_other_columns_and_unicode(event):
    p = event / "people.csv"
    p.write_text("Name;Score\nJosé Núñez;A\nZoë Ünal;B\n", encoding="utf-8")
    cfg = json.loads((event / "certqr.json").read_text())
    cfg["extra_text"] = [{"text": "Score: {score}", "pos": [1600, 1100], "size": 28}]
    (event / "certqr.json").write_text(json.dumps(cfg))
    main(["make"])
    text = p.read_text(encoding="utf-8")
    assert text.splitlines()[0] == "Name;Score;id"
    assert "José Núñez;A;CERT-" in text
    assert "José_Núñez.png" in os.listdir(event / "output/images")


def test_first_and_last_name_columns(tmp_path):
    p = tmp_path / "list.csv"
    p.write_text("First Name,Last Name,email\nAda,Lovelace,a@x.org\n")
    assert [f["name"] for _, f in PeopleList(str(p)).entries()] == ["Ada Lovelace"]


def test_missing_name_column_is_a_clear_error(event, capsys):
    (event / "people.csv").write_text("nome\nAda\n")
    with pytest.raises(SystemExit):
        main(["make"])
    assert "needs a column called 'name'" in capsys.readouterr().err


def test_xlsx_input(event):
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.Workbook()
    wb.active.append(["name", "date"])
    wb.active.append(["Ada Lovelace", None])
    wb.active.append(["Grace Hopper", "2026-03-01"])
    wb.save(event / "people.xlsx")
    main(["make", "people.xlsx"])
    assert len(certs(event)) == 2


def test_import_ids_restores_lost_records(event):
    main(["make"])
    saved = ids(event / "people.csv")
    links = event / "links-backup.csv"
    links.write_bytes((event / "output/links.csv").read_bytes())
    import shutil
    shutil.rmtree(event / "output")
    (event / "people.csv").write_text("name\nAda Lovelace\nGrace Hopper\nKatherine Johnson\n")
    main(["import-ids", str(links)])
    main(["make"])
    assert ids(event / "people.csv") == saved


def test_bad_config_messages(event, capsys):
    (event / "certqr.json").write_text('{"base_url": "https://x.org/", }')
    with pytest.raises(SystemExit):
        main(["make"])
    assert "not valid JSON" in capsys.readouterr().err


def test_list(event, capsys):
    main(["make"])
    capsys.readouterr()
    main(["list", "grace"])
    out = capsys.readouterr().out
    assert "Grace Hopper" in out and "1 of 3" in out


def test_legacy_script_still_works(tmp_path):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "make_certificates.py"),
                        "--config", "configs/demo.json", "examples/people.csv"],
                       cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(os.listdir(tmp_path / "output/demo/images")) == 5
    assert (tmp_path / "output/demo/people.csv").is_file()


def test_web_tool_is_built_from_current_sources():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_web", os.path.join(ROOT, "tools", "build_web.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with open(os.path.join(ROOT, "certqr", "assets", "web", "index.html"), encoding="utf-8") as f:
        assert f.read() == mod.build(), "run: python tools/build_web.py"


def test_gui_serves_the_web_tool():
    import urllib.request
    proc = subprocess.Popen([sys.executable, "-m", "certqr", "gui", "--no-browser", "--port", "0"],
                            cwd=ROOT, stdout=subprocess.PIPE, text=True)
    try:
        line = proc.stdout.readline()
        url = line.split(": ", 1)[1].strip()
        with urllib.request.urlopen(url, timeout=10) as r:
            page = r.read().decode("utf-8")
        assert "<title>Certificate QR generator</title>" in page
        assert "window.CQ_ASSETS" in page
    finally:
        proc.terminate()
        proc.wait(timeout=10)
