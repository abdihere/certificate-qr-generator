# certificate-qr-generator

Make **certificate images in bulk** from a blank template and a list of names. Every certificate gets a **unique ID** and a **QR code**. Scanning the QR opens a **verification page** on your own website that shows the certificate and confirms it is genuine. A second page, **`find.html`**, lets people look up their own name and get their certificate link, so you can hand out one link instead of 60 files.

No server and no database: everything you upload is static files.

![Example certificate](docs/example-certificate.png)

## Contents

- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Run it on NixOS / Nix](#run-it-on-nixos--nix)
- [Using your own template](#using-your-own-template)
- [The people list (CSV)](#the-people-list-csv)
- [Config reference](#config-reference)
- [Publishing: what to upload](#publishing-what-to-upload)
- [The verification page (`index.html`)](#the-verification-page-indexhtml)
- [The find-your-name page (`find.html`)](#the-find-your-name-page-findhtml)
- [The links list (`links.csv`)](#the-links-list-linkscsv)
- [Editing the list of people](#editing-the-list-of-people)
- [Troubleshooting](#troubleshooting)
- [Privacy and security notes](#privacy-and-security-notes)
- [Project layout](#project-layout)

## What you get

Running the script once produces:

```
output/<name>/
├── images/                 certificate PNGs, one per person  (for emailing / printing)
├── people.csv              the master list: name, workshop, date, id  (edit this, see below)
├── links.csv               name, ID, verification link, image link  (keep for yourself)
└── site/                   everything to upload to your website
    ├── index.html          verification page, opened by the QR code
    ├── find.html           searchable list of names, the page you hand out
    └── certs/
        ├── <ID>.json       the record the verification page reads
        └── <ID>.png        the certificate image shown on the page
```

How the pieces fit:

| Who | Uses | For |
|-----|------|-----|
| Participant | `find.html` | type name, then **View** or **Download** their certificate |
| Anyone who scans a certificate | `index.html?id=<ID>` (via the QR) | see "✓ Verified" with the name, workshop, date and the certificate itself |
| You | `images/`, `links.csv`, `people.csv` | send certificates directly, mail-merge links, or edit the list later |

## Quick start

```bash
git clone https://github.com/abdihere/certificate-qr-generator.git
cd certificate-qr-generator

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python make_certificates.py --config configs/demo.json examples/people.csv
```

The demo writes to `output/demo/`. Open `output/demo/images/` to see the certificates.

## Run it on NixOS / Nix

Nothing to `pip install`. Pick one:

```bash
# 1. dev shell (shell.nix): Python with Pillow and qrcode
nix-shell
python make_certificates.py --config configs/demo.json examples/people.csv

# 2. flakes: dev shell
nix develop
python make_certificates.py --config configs/demo.json examples/people.csv

# 3. flakes: run directly, no checkout needed
nix run github:abdihere/certificate-qr-generator -- \
  --config configs/demo.json examples/people.csv

# 4. no files at all
nix-shell -p 'python3.withPackages (ps: [ ps.pillow ps.qrcode ])' \
  --run 'python make_certificates.py --config configs/demo.json examples/people.csv'
```

With `nix run`, paths you pass (`--config`, the CSV) are looked up in your current folder first, then inside the bundled repo, and output always goes to `./output/` in your current folder. For your own event, run it from a folder that holds your template and fonts.

## Using your own template

1. Export a **blank** certificate (no name, no QR, no ID) from Canva or similar, as PNG or JPG. About 2000 px wide works well.
2. Leave empty space where the name, QR code and ID will go, for example a "Verifiable with ID:" label with room under it.
3. Make a folder `private/` for your files. It is **git-ignored**, so real names, templates and licensed fonts never reach GitHub:

   ```
   private/template.jpg
   private/Archibarzo.ttf        (your name font)
   private/people.csv
   private/myevent.json          (your config, copied from configs/demo.json)
   ```
4. Edit the config (see the [reference](#config-reference)): the website address, text, file paths and the pixel positions of the name, QR and ID.
5. Run:

   ```bash
   python make_certificates.py --config private/myevent.json private/people.csv
   ```
6. Open one image in `output/<out_dir>/images/`. If something is off, adjust the coordinates and run again. Re-running is safe: people keep their IDs.

All positions are **pixels of your template image**. To find a spot, open the template in any image viewer and read the cursor coordinates.

## The people list (CSV)

A CSV with a header row. Only `name` is required:

```csv
name,workshop,date,id
Ada Lovelace,,,
Grace Hopper,Advanced Course,2026-12-01,
```

- `workshop` and `date` are optional per person. Blank means the config's `workshop` and `date`.
- `id` is optional and normally blank the first time. After a run, the script writes `output/<name>/people.csv` with every person's ID filled in. **Use that file as your list from then on**; see [Editing the list of people](#editing-the-list-of-people).
- Extra spaces in names are cleaned up.
- If the same person appears twice (same ID, or same name, workshop and date), the second row is skipped with a message. To issue two different people with the same name, give them different workshop or date text.
- Save the file as UTF-8. Names with accents work, as long as your name font has those letters.

## Config reference

| Key | Meaning |
|-----|---------|
| `base_url` | Folder on your website where `site/` will be uploaded. The QR codes link here. A trailing `/` is added if missing |
| `issuer` | Shown on the verification page as "Issued by" |
| `workshop`, `date` | Defaults for everyone. `workshop` is also the heading of `find.html` |
| `id_prefix` | Start of every ID, e.g. `EP26` gives `EP26-K7QD-3MXA` |
| `template` | Blank certificate image |
| `name_font`, `id_font` | `.ttf` / `.otf` files |
| `name_center` | `[x, y]` centre of the name |
| `name_max_size`, `name_max_width` | The name starts at this font size and shrinks until it fits this width |
| `name_color` | Name colour, e.g. `"#1B2B44"` |
| `qr_box` | `[x, y]` top-left corner of the QR code |
| `qr_size` | QR size in pixels. Rounded down to whole pixels per module for sharp edges. Keep it above ~130 px on a 2000 px template |
| `id_pos` | `[x, y]` left end of the ID's baseline. Put it directly under your "Verifiable with ID:" label |
| `id_size`, `id_color` | ID font size and colour |
| `out_dir` | Output folder, relative to where you run the command |

Paths in a config are looked up relative to where you run the command, then relative to the repo.

## Publishing: what to upload

Upload everything inside `output/<name>/site/` to the folder in `base_url`, keeping the structure:

```
<base_url>index.html
<base_url>find.html
<base_url>certs/<ID>.json
<base_url>certs/<ID>.png
```

Any static host works: shared hosting, Netlify, GitHub Pages. Do **not** upload `links.csv` or `images/`.

Then check three things:

1. `<base_url>find.html` loads and lists names.
2. **View** opens a certificate with "✓ Verified".
3. Scan a QR code from a generated image with your phone.

## The verification page (`index.html`)

This is what the QR code opens: `<base_url>?id=<ID>`.

- It reads the ID from the address, loads `certs/<ID>.json`, and shows **✓ Verified certificate** with the name, workshop, date, issuer and ID, then the certificate image with a **Download certificate** button.
- An unknown or mistyped ID shows **Not verified**, and an address with no ID asks you to scan a QR code.
- It works from any static host and in light or dark mode.

## The find-your-name page (`find.html`)

`find.html` is a one-page lookup for your participants. Hand out its address, for example `https://your-site.org/certificates/myevent/find.html`, and put it on a slide, a poster or in an email.

What people see:

- The workshop title and a search box, with all names listed alphabetically below it.
- Typing filters the list as you go. It ignores capital letters and accents, and word order doesn't matter, so `broujerdi negar` finds "Negar Hajireza Broujerdi". A counter shows how many names match.
- Each name has **View**, which opens their verification page with the certificate, and **Download**, which saves the PNG.
- If nothing matches, it suggests checking the spelling or searching just a first or last name.
- It works on phones, in dark mode, and needs no login.

How it works:

- It is a static file. The list of names is written **inside** the HTML when you run the script, so there is no server and no extra request to load the list.
- Its buttons point to `./?id=<ID>` and `certs/<ID>.png`, so `find.html` must sit in the same folder as `index.html` and `certs/`. If **View** or **Download** gives a 404, that is almost always the cause.
- It is rebuilt every time you run `make_certificates.py`, so it always matches your current list. Edit `people.csv` and re-run to add or remove names (see [Editing the list of people](#editing-the-list-of-people)). To rebuild only this page from an existing `links.csv`:

  ```bash
  python tools/build_directory.py --config private/myevent.json output/myevent/links.csv
  ```
- To change its look or wording, edit `verify/find.html` (the colours are variables at the top) and re-run. Keep the line `var DATA = /*__DATA__*/ ...`, because the script replaces it with the names.

It has `noindex` set so search engines should skip it, but **anyone with the link can see every name on it**. See the [privacy notes](#privacy-and-security-notes).

## The links list (`links.csv`)

`output/<name>/links.csv` has one row per person:

| Column | Example |
|--------|---------|
| `name` | Ada Lovelace |
| `id` | `EP26-K7QD-3MXA` |
| `verify_link` | `https://…/?id=EP26-K7QD-3MXA` |
| `image_link` | `https://…/certs/EP26-K7QD-3MXA.png` |
| `file` | `Ada_Lovelace.png` (the local file in `images/`) |

Open it in Excel or Sheets for a mail merge, or to send each person their own link. It is saved with a BOM so Excel reads non-English names correctly. Keep it private; it is not part of `site/`.

## Editing the list of people

After the first run, `output/<name>/people.csv` is your **master list**. It has the same columns as the input, plus each person's `id`. To change anything, edit that file (Excel, Sheets or a text editor) and run again with it as the input:

```bash
python make_certificates.py --config private/myevent.json output/myevent/people.csv
```

The `id` column is what ties a row to a certificate, so each person's QR code keeps working through edits. The script always prints a summary first, for example:

```
5 people: 1 new, 1 changed, 3 unchanged, 1 no longer in the list
  + Marie Curie  (EP26-NGU8-WD3W)
  ~ Grace Hopper -> Grace M. Hopper  (EP26-GQHU-3A6C, same QR code)
  - Alan Turing  (EP26-ERAM-KQN4)
```

Add `--dry-run` to see that summary **without writing anything**. It's a good habit before a real run.

| I want to… | Do this in `people.csv` | Result |
|------------|-------------------------|--------|
| **Add** a person | Add a row with the name, leave `id` empty | Gets a new ID and certificate |
| **Fix a typo** or change a name | Edit the `name`, **keep the `id`** | Same ID and QR code; the image and verification page show the new name |
| Change someone's workshop or date | Edit it, keep the `id` | Same as above |
| **Remove** a person from the handout list | Delete their row | They disappear from `find.html` and `links.csv`, but their certificate **stays online and still verifies** |
| **Revoke** a certificate | Delete the row and run with `--prune` | Their `.json` and `.png` are deleted, so their QR code now says "Not verified" |

After any edit, upload the **whole `site/` folder again**: new `certs/` files, the changed ones, and the new `find.html`. Re-uploading is safe.

Things to know:

- **Always run with the full list.** If you pass a CSV of only the new people, everyone else counts as "no longer in the list" and `find.html` would show only the new ones. (Nothing is deleted unless you also pass `--prune`.)
- **Renaming without the `id`** is treated as removing one person and adding another, which creates a new ID and QR code. The summary shows this as a `+` and a `-`, which is the sign to stop and add the `id` back.
- `images/` is cleared and rebuilt on every run, so don't keep your own files in it.
- **Don't delete `output/<name>/site/certs/`.** It is the record of what you've issued. If you lost it but still have an old `links.csv` or `people.csv`, restore the IDs first, once, before running the generator:

  ```bash
  python tools/import_links.py --config private/myevent.json path/to/links.csv
  ```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Name font not found` / `Template not found` | Check the paths in your config. They are relative to where you run the command |
| The QR scans but the page says "Certificate not found" | The `certs/` folder or the `.json` file wasn't uploaded, or `base_url` differs from the real address |
| `find.html` lists names but **View**/**Download** give 404 | `find.html` isn't in the same folder as `index.html` and `certs/` |
| Name looks wrong or letters are missing | The font lacks those characters. Try another font |
| Name overlaps other text | Lower `name_max_size`, or move `name_center` |
| QR is hard to scan | Increase `qr_size`, or make sure it sits on a plain light background |
| IDs changed after re-running | `site/certs/` was missing. Use `tools/import_links.py` next time |
| Someone got a new ID after I fixed their name | You edited the name but removed or blanked the `id`. Put it back |
| `find.html` shows only some people | You ran with a partial CSV. Use the full `people.csv` |

## Privacy and security notes

- Both public pages show **names**. `find.html` shows all names at once; the verification page shows one name per ID. If your participants shouldn't be listed together, don't upload `find.html` and hand out individual links from `links.csv` instead.
- IDs are random (about 40 bits of randomness each), so they can't be guessed from one another.
- Verification proves that an ID is on your list. It doesn't stop someone from copying someone else's certificate image together with its QR code, which is why the page shows the name next to the certificate.
- Removing someone from the list does not take their certificate offline; use `--prune` for that.
- Only the name, workshop, date, issuer and certificate image are published. Don't put sensitive data in extra CSV columns.

## Project layout

```
make_certificates.py     the generator
configs/demo.json        example config
verify/index.html        verification page
verify/find.html         find-your-name page
examples/                demo template and names
fonts/                   demo fonts (SIL OFL), see fonts/README.md
tools/                   demo template drawer, find-page rebuilder, ID importer
shell.nix, flake.nix     Nix / NixOS support
.github/workflows/       CI: builds the demo on every push
private/                 your templates, names and licensed fonts (git-ignored)
```

## License

MIT for the code. Bundled fonts are SIL Open Font License; see `fonts/README.md`.
