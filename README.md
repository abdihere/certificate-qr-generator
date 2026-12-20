# certificate-qr-generator (`certqr`)

[![tests](https://github.com/abdihere/certificate-qr-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/abdihere/certificate-qr-generator/actions/workflows/ci.yml)
[![web tool](https://img.shields.io/badge/web_tool-open-ff7a1a)](https://abdihere.github.io/certificate-qr-generator/)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Make **certificates in bulk** from a blank template and a list of names. Every certificate gets a **unique ID** and a **QR code**. Scanning the QR opens a **verification page** on your own website that shows the certificate and confirms it is genuine. A second page, **`find.html`**, lets people look up their own name, so you hand out one link instead of 60 files.

No server and no database: what you upload is a folder of static files.

<p align="center">
  <img src="docs/example-certificate.png" alt="A generated certificate with its QR code and ID" width="64%">
  <img src="docs/verify-page.png" alt="The verification page that the QR code opens" width="27%">
</p>

Use it two ways, with the same results:

- **Point and click** in the browser: **[open the web tool](https://abdihere.github.io/certificate-qr-generator/)**, or run `certqr gui` for the same tool in its own window. Drag the name, QR code and ID into place, load your list, download a ZIP.
- **Command line**: `certqr make`, for scripts and big lists.

![The web tool](docs/web-tool.png)

```bash
pip install git+https://github.com/abdihere/certificate-qr-generator
certqr gui            # point and click
# or
certqr init myevent && cd myevent
certqr preview        # check the layout
certqr make --pdf     # images, PDFs and the website
certqr serve          # try the website on your computer
```

## Contents

- [Install](#install)
- [Point-and-click tool](#point-and-click-tool)
- [Quick start (command line)](#quick-start-command-line)
- [Using your own template](#using-your-own-template)
- [The list of people](#the-list-of-people)
- [Editing the list later](#editing-the-list-later)
- [Settings](#settings)
- [Commands](#commands)
- [Publishing: what to upload](#publishing-what-to-upload)
- [The two web pages](#the-two-web-pages)
- [Troubleshooting](#troubleshooting)
- [Privacy and security notes](#privacy-and-security-notes)
- [Upgrading from `make_certificates.py`](#upgrading-from-make_certificatespy)
- [Project layout](#project-layout)

## Install

Needs Python 3.10 or newer.

```bash
pip install git+https://github.com/abdihere/certificate-qr-generator
# or, to keep it in its own environment:
pipx install git+https://github.com/abdihere/certificate-qr-generator
# to read .xlsx lists as well:
pip install "certqr[xlsx] @ git+https://github.com/abdihere/certificate-qr-generator"
```

**Nix / NixOS**, nothing to install:

```bash
nix run github:abdihere/certificate-qr-generator -- init myevent
nix profile install github:abdihere/certificate-qr-generator     # keep `certqr` around
```

From a checkout: `pip install -e .`, or `nix develop` / `nix-shell` and then `python -m certqr ...`.

Check it works: `certqr --version`.

## Point-and-click tool

Open **https://abdihere.github.io/certificate-qr-generator/**, or run `certqr gui` (it opens the same tool in its own window and works offline). Nothing is uploaded: the names, template and certificates stay in your browser, which also remembers your work for next time.

1. **Event and template.** Set the website address you'll upload to, the workshop, issuer and date. **Change template…** loads your blank certificate.
2. **People.** **Load list** reads a CSV or Excel file (a `name` column, or `first name` + `last name`). Or type names, one per line. Click a name to preview it; edit it in place and it keeps its ID.
3. **Place things.** Drag the name, the QR code and the ID on the preview. Drag a side of the red name box to change its width and the corner of the QR code to resize it. Arrow keys nudge. **Longest name** shows the hardest one to fit. Fonts, sizes and colours are in the panel; upload your own `.ttf`/`.otf`. Names in other scripts (Persian, Arabic…) fall back to your computer's fonts, or to a font you choose.
4. **Extra text** adds more lines per person, e.g. `Grade: {score}` from a `score` column.
5. **Make certificates** downloads a ZIP: the website to upload (`output/site/`), one PNG per person, optional PDFs, `links.csv`, and your project (`people.csv` with the IDs, `certqr.json`, template, fonts).

**Keep the ZIP.** Next time, **Open…** it: everyone keeps their ID and QR code, and you can add or fix names. The ZIP is also a folder the command line understands: unzip it and run `certqr make`. You can drop files anywhere on the page too: a list, a template, a font, a `certqr.json` or a saved ZIP. Undo and Redo cover layout and list changes.

## Quick start (command line)

```bash
certqr init myevent
cd myevent
```

This makes a folder with everything needed for a first run:

```
myevent/
├── certqr.json     settings: website address, texts, positions
├── people.csv      the names, one per line
├── template.png    an example blank certificate (replace it with yours)
└── fonts/          two free example fonts
```

1. Open `certqr.json` and set at least `base_url` (the web folder you'll upload to), `issuer` and `workshop`.
2. Put your names in `people.csv` (or use an Excel/Google Sheets export, see [below](#the-list-of-people)).
3. Run:

   ```bash
   certqr preview         # output/preview.png: one certificate with a pixel grid
   certqr make --pdf      # all certificates
   certqr serve           # then open http://localhost:8000/find.html
   ```

`make` writes:

```
output/
├── images/                one PNG per person (to email or print)
├── pdf/                   one PDF per person + all-certificates.pdf (with --pdf)
├── links.csv              name, ID, verification link, image link (for a mail merge)
└── site/                  everything to upload to your website
    ├── index.html         verification page, opened by the QR code
    ├── find.html          searchable list of names, the page you hand out
    └── certs/<ID>.json    one record per certificate
        certs/<ID>.png     the certificate shown on the page
```

and saves each person's ID into an `id` column in `people.csv`. That column is what keeps a person's QR code the same when you run again.

| Who | Uses | For |
|-----|------|-----|
| Participant | `find.html` | type their name, then **View** or **Download** their certificate |
| Anyone who scans a certificate | `index.html?id=<ID>` (via the QR) | see "✓ Verified" with name, workshop, date and the certificate |
| You | `images/`, `pdf/`, `links.csv` | send certificates directly, print them, or mail-merge links |

## Using your own template

1. Export a **blank** certificate (no name, no QR, no ID) from Canva or similar, as PNG or JPG. About 2000 px wide works well.
2. Leave empty space where the name, the QR code and the ID go, e.g. a "Verifiable with ID:" label with room under it.
3. Save it in your event folder and set `"template"` in `certqr.json`. Put your font files there too and set `"name_font"` / `"id_font"`.
4. Run `certqr preview` and open `output/preview.png`:

   ![Preview with guides](docs/preview.png)

   The grid numbers are pixels of your template. The **red box** is where the name goes (it shrinks to fit the box width), **blue** is the QR code, **green** is the baseline the ID sits on, **orange** marks any extra text. Move things by changing `name_center`, `qr_box` and `id_pos`, and run `certqr preview` again. It uses the longest name in your list, so you see the hardest case. `--name "Someone"` tries a specific name, `--clean` drops the guides, `--open` opens the image.

5. When it looks right, `certqr make`.

**Names in other scripts.** If some names use letters your name font doesn't have (for example Persian or Arabic names with a Latin script font), `certqr` warns you and names them. Set `"name_font_fallback"` to a font that has those letters (e.g. [Vazirmatn](https://github.com/rastikerdar/vazirmatn) or Noto Sans Arabic): those names are drawn with it, the rest keep the main font. Right-to-left letters are joined and ordered correctly when Pillow has text shaping (libraqm); `certqr` warns if yours doesn't.

**Text that differs per person.** Anything besides the name, e.g. a grade or the date when people attended different sessions, goes in `extra_text`. Each item draws a line of text, filled from the person's row:

```json
"extra_text": [
  { "text": "Score: {score}", "pos": [1630, 1100], "size": 30, "color": "#1B2B44" },
  { "text": "{workshop}, {date}", "pos": [1000, 800], "size": 38, "max_width": 1400,
    "font": "fonts/MySerif.ttf" }
]
```

Placeholders: `{name}`, `{id}`, `{workshop}`, `{date}`, `{issuer}` and any column in your list (header in lower case, e.g. a `Score` column is `{score}`). Optional keys: `font` (default: `id_font`), `size` (32), `color`, `anchor` (`"mm"` = centred on `pos`; `"ls"` = left end of the baseline; see Pillow's [text anchors](https://pillow.readthedocs.io/en/stable/handbook/text-anchors.html)), `max_width` (shrink to fit).

## The list of people

A **CSV** or an **Excel `.xlsx`** file with a header row. Only a `name` column is needed:

```csv
name,workshop,date,id
Ada Lovelace,,,
Grace Hopper,Advanced Course,2026-12-01,
```

- Column names are not case-sensitive (`Name` works). Instead of `name` you can have `first name` and `last name` columns, e.g. from a Google Form.
- Any delimiter works (`,` `;` tab), so CSVs saved by Excel in any language are fine. Other columns (email, phone…) are ignored unless you use them in `extra_text`, and they are never published.
- `workshop` and `date` are optional per person; empty means the value from `certqr.json`.
- `id` is filled in by `certqr make` (with `"write_ids": true`, the default in `certqr init`). IDs are not written into `.xlsx` files; `output/people.csv` gets them instead, so use that CSV as your list from then on (or copy the `id` column into your sheet).
- Extra spaces in names are cleaned up. Names in any language work if the font has the letters.
- The same person twice (same ID, or same name, workshop and date) is skipped with a message. Two different people with the same name need different workshop or date text.

## Editing the list later

Edit `people.csv` and run `certqr make` again. The script prints what will change first:

```
5 people: 1 new, 1 changed, 3 unchanged, 1 no longer in the list
  + Marie Curie  (EP26-NGU8-WD3W)
  ~ Grace Hopper -> Grace M. Hopper  (EP26-GQHU-3A6C, same QR code)
  - Alan Turing  (EP26-ERAM-KQN4)
```

`certqr make --dry-run` shows that summary **without writing anything**.

| I want to… | Do this in `people.csv` | Result |
|------------|-------------------------|--------|
| **Add** a person | Add a row, leave `id` empty | New ID and certificate |
| **Fix a typo** or change a name | Edit the name, **keep the `id`** | Same ID and QR code; image and page show the new name |
| Change someone's workshop or date | Edit it, keep the `id` | Same as above |
| **Remove** a person from the handout | Delete their row | Gone from `find.html` and `links.csv`, but their certificate **still verifies** |
| **Revoke** a certificate | Delete the row, run `certqr make --prune` | Their record and image are deleted; their QR now says "Not verified" |

Then upload the **whole `site/` folder again**. Re-uploading is safe.

Things to know:

- **Always run with the full list.** A list of only the new people makes everyone else "no longer in the list" (nothing is deleted without `--prune`, but `find.html` would only show the new ones).
- **Renaming without the `id`** counts as removing one person and adding another, with a new QR code. The summary then shows a `+` and a `-`: put the `id` back.
- `images/` and `pdf/` are rebuilt on every run; don't keep your own files there.
- **Don't delete `output/site/certs/`.** It is the record of what you've issued. If you lost it but still have an old `links.csv` or `people.csv` with IDs: `certqr import-ids old-links.csv`, then `certqr make`.

## Settings

`certqr.json`. Paths are relative to the folder the config is in (then the current folder).

| Key | Meaning |
|-----|---------|
| `base_url` | Web folder where `output/site/` will be uploaded. The QR codes link here. **Required** |
| `issuer` | Shown on the verification page as "Issued by" |
| `workshop`, `date` | Defaults for everyone. `workshop` is also the heading of `find.html` |
| `id_prefix` | Start of every ID, e.g. `EP26` gives `EP26-K7QD-3MXA`. A-Z, 0-9 and `-` |
| `people` | The list used when you don't name one on the command line, e.g. `"people.csv"` |
| `write_ids` | `true`: save IDs into the list's `id` column. `false`: write `output/people.csv` instead |
| `template` | Blank certificate image. **Required** |
| `name_font`, `id_font` | `.ttf` / `.otf` files. **Required** |
| `name_font_fallback` | Font for names that `name_font` can't draw (other scripts) |
| `name_center` | `[x, y]` centre of the name |
| `name_max_size`, `name_max_width` | The name starts at this size and shrinks until it fits this width |
| `name_min_size` | Smallest size the name may shrink to (default 20) |
| `name_color` | e.g. `"#1B2B44"` |
| `qr_box` | `[x, y]` top-left corner of the QR code |
| `qr_size` | QR size in pixels, rounded down to whole pixels per module for sharp edges. Keep it above ~130 px on a 2000 px template |
| `id_pos` | `[x, y]` left end of the ID's baseline. Put it right under your "Verifiable with ID:" label |
| `id_size`, `id_color` | ID font size and colour |
| `extra_text` | Extra lines of text per person, see [above](#using-your-own-template) |
| `pdf_paper` | Page size for `--pdf`: `"A4"` (default), `"A3"`, `"A5"`, `"Letter"`, `"Legal"`, or the long side in mm. The page keeps the template's proportions |
| `out_dir` | Output folder, relative to where you run the command (default `output`) |

Keys starting with `//` or `_` are comments. Misspelled keys get a warning.

## Commands

| Command | Does |
|---------|------|
| `certqr gui` | The point-and-click tool in its own window, served from this computer only. `--port`, `--no-browser` |
| `certqr init [folder]` | New event folder with a config, list, example template and fonts. Never overwrites your files (`--force` replaces only `certqr.json`) |
| `certqr preview [list]` | One certificate with a pixel grid and layout guides → `output/preview.png`. `--name`, `--clean`, `--open`, `-o FILE` |
| `certqr make [list]` | All certificates, `links.csv` and the website. `--pdf`, `--dry-run`, `--prune` |
| `certqr serve` | Serves `output/site/` at `http://localhost:8000` to check the pages. `--host 0.0.0.0` to open it from a phone on the same Wi-Fi |
| `certqr list [text]` | Lists issued certificates, or finds them by part of a name or ID. `--links` adds the verification links |
| `certqr import-ids FILE` | Restores issued IDs from an old `links.csv` / `people.csv` |

Every command takes `-c FILE` / `--config FILE` to use a config other than `certqr.json` in the current folder. `certqr <command> -h` shows all options.

## Publishing: what to upload

Upload everything inside `output/site/` to the folder in `base_url`, keeping the structure:

```
<base_url>index.html
<base_url>find.html
<base_url>certs/<ID>.json
<base_url>certs/<ID>.png
```

Any static host works: shared hosting, GitHub Pages, Netlify, Cloudflare Pages. Do **not** upload `links.csv`, `images/` or `pdf/`.

Then check three things:

1. `<base_url>find.html` loads and lists names.
2. **View** opens a certificate with "✓ Verified".
3. Scan a QR code from a generated image with your phone.

## The two web pages

**Verification page (`index.html`).** This is what the QR code opens: `<base_url>?id=<ID>`. It loads `certs/<ID>.json` and shows **✓ Verified certificate** with the name, workshop, date, issuer and ID, then the certificate with a **Download** link. An unknown ID shows **Not verified**. Works on phones and in dark mode.

**Find-your-name page (`find.html`).** Hand out its address, e.g. on a slide or in an email. People see the workshop title, a search box and all names. Search ignores capitals and accents, and word order doesn't matter (`hopper grace` finds "Grace Hopper"). Each name has **View** and **Download**.

- The names are written **inside** `find.html` by `certqr make`, so there's no server and no extra request. It is rebuilt on every run.
- Its buttons point to `./?id=<ID>` and `certs/<ID>.png`, so `find.html` must sit in the same folder as `index.html` and `certs/`.
- To change the look or wording, edit `certqr/assets/verify/*.html` in a checkout (colours are variables at the top) and reinstall. Keep the line `var DATA = /*__DATA__*/ ...` in `find.html`.

`links.csv` has one row per person: `name`, `id`, `verify_link`, `image_link`, `file` (the PNG in `images/`). Use it for a mail merge to send each person their own link. It is saved with a BOM so Excel shows non-English names correctly. Keep it private.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `No certqr.json in this folder` | `cd` into your event folder, or pass `--config path/to/certqr.json` |
| `needs a column called 'name'` | Rename the column with the names to `name` |
| `... not found` | Check the paths in `certqr.json`. They are relative to the config's folder |
| `has no letters for ...` / names show as boxes | The font lacks those characters. Set `name_font_fallback`, or use another font |
| `could not save the IDs into people.csv` | The file is open in Excel. Close it and run again |
| QR scans but the page says "Certificate not found" | `certs/` or the `.json` wasn't uploaded, or `base_url` differs from the real address |
| `find.html` lists names but **View**/**Download** give 404 | `find.html` isn't in the same folder as `index.html` and `certs/` |
| Name overlaps other text | Lower `name_max_size` or `name_max_width`, or move `name_center`. Check with `certqr preview` |
| QR is hard to scan | Increase `qr_size`, or put it on a plain light background |
| Someone got a new ID after I fixed their name | The `id` was removed or blanked. Put it back |
| IDs changed after re-running | `output/site/certs/` was missing. Use `certqr import-ids` with an old `links.csv` |
| `find.html` shows only some people | You ran with a partial list. Use the full one |

## Privacy and security notes

- Both public pages show **names**. `find.html` shows all names at once; the verification page shows one name per ID. If participants shouldn't be listed together, don't upload `find.html`; send individual links from `links.csv` instead.
- Only the name, workshop, date, issuer and the certificate image are published. Other columns in your list (email etc.) are never written to `site/`, except text you print on the certificate with `extra_text`.
- IDs are random (about 40 bits each), so they can't be guessed from one another.
- Verification proves that an ID is on your list. It doesn't stop someone from copying another person's certificate and QR code, which is why the page shows the name next to the certificate.
- Removing someone from the list does not take their certificate offline; `--prune` does.
- Keep real lists and licensed fonts out of git. Inside a checkout of this repo, `private/` is git-ignored for that.

## Upgrading from `make_certificates.py`

Old commands still work, from anywhere:

```bash
python make_certificates.py --config private/myevent.json private/people.csv
```

`python tools/build_directory.py` is gone (`make` rebuilds `find.html`), and `python tools/import_links.py` is now `certqr import-ids`. To move an existing event to the new layout: put the config, template, fonts and list in one folder, rename the config to `certqr.json`, make its paths relative to that folder, add `"people": "people.csv"` and `"write_ids": true`, and use `output/<name>/people.csv` (which has the IDs) as `people.csv`. Keep `out_dir` pointing at your existing output so `site/certs/` is reused.

## Project layout

```
certqr/                  the package (`certqr` command)
  cli.py                 commands (`certqr gui` serves assets/web/)
  build.py               IDs, plan, writing output
  people.py              reading CSV / xlsx lists, saving IDs back
  render.py              drawing certificates and the preview
  pdf.py                 small streaming PDF writer
  site.py                verification + find pages
  assets/                web pages, demo template, demo config, fonts (SIL OFL)
  assets/web/index.html  the point-and-click tool, built (don't edit)
web/app.html             source of the point-and-click tool
web/vendor/qrcode.js     QR library (qrcode-generator, MIT)
tools/build_web.py       builds web/app.html into one file: `python tools/build_web.py`
make_certificates.py     old entry point, same as `certqr make`
tests/                   pytest suite
tools/                   script that draws the demo template
flake.nix, shell.nix     Nix / NixOS
.github/workflows/       tests on Linux, macOS, Windows; GitHub Pages for the web tool
```

## License

MIT for the code. Bundled fonts are SIL Open Font License; see `certqr/assets/fonts/README.md`.
