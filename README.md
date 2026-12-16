# certificate-qr-generator

Batch-make **certificate images** from a blank template and a list of names. Every certificate gets a **unique ID** and a **QR code** that opens a verification page on your own website ("✓ Verified certificate — Name, workshop, date, issuer").

No server, no database: the verification page is one static HTML file plus one small JSON file per certificate.

![Example certificate](docs/example-certificate.png)

## How it works

1. You export a blank certificate (no name, no QR, no ID) from Canva or similar.
2. The script writes each person's name, a QR code and an ID onto it and saves a PNG.
3. It also writes `site/index.html` and `site/certs/<ID>.json`. Upload those to your website.
4. Scanning the QR opens `base_url?id=<ID>`, and the page looks up `certs/<ID>.json`.

IDs look like `DEMO-K7QD-3MXA`. They avoid lookalike characters (0/O, 1/I/L) and are random, so they can't be guessed from one another.

## Quick start

```bash
git clone https://github.com/<you>/certificate-qr-generator.git
cd certificate-qr-generator

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python make_certificates.py --config configs/demo.json examples/people.csv
```

Results appear in `output/demo/`:

```
output/demo/images/Ada_Lovelace.png      the certificates (for emailing / printing)
output/demo/links.csv                    name, ID, verification link, image link
output/demo/site/index.html              verification page
output/demo/site/certs/DEMO-XXXX-XXXX.json   record for the page
output/demo/site/certs/DEMO-XXXX-XXXX.png    the certificate shown on the page
```

## NixOS / Nix

No pip or venv needed. `shell.nix` provides Python with Pillow and qrcode:

```bash
nix-shell                       # opens a shell with everything installed
python make_certificates.py --config configs/demo.json examples/people.csv
```

One-off, without the file:

```bash
nix-shell -p 'python3.withPackages (ps: [ ps.pillow ps.qrcode ])' \
  --run 'python make_certificates.py --config configs/demo.json examples/people.csv'
```

With flakes enabled, `nix shell` works too if you wrap the same package list in a flake; `shell.nix` is the simplest route.

## Keeping IDs you already handed out

IDs are remembered in `output/<name>/site/certs/*.json`. If you've lost that folder but still have the old `links.csv`:

```bash
python tools/import_links.py --config configs/myevent.json private/links.csv
```

Run it once before `make_certificates.py`.

## Using your own template

1. Copy `configs/demo.json` to `configs/myevent.json`.
2. Put your blank template (2000 px wide works well) and fonts in `private/` (git-ignored, so participant data and licensed fonts never get committed).
3. Edit the config:

| Key | Meaning |
|-----|---------|
| `base_url` | Folder on your site where `site/` will be uploaded (the QR links here) |
| `issuer`, `workshop`, `date` | Shown on the verification page; `workshop` and `date` can also be set per person in the CSV |
| `id_prefix` | Start of every ID, e.g. `EP26` |
| `template`, `name_font`, `id_font` | File paths, relative to the repo folder |
| `name_center`, `name_max_size`, `name_max_width`, `name_color` | Name placement; the font shrinks automatically for long names |
| `qr_box`, `qr_size` | Top-left corner and size of the QR code, in template pixels |
| `id_pos`, `id_size`, `id_color` | Left end of the ID's baseline. Put it directly under your "Verifiable with ID:" label |
| `out_dir` | Where output goes |

All positions are in pixels of your template image.

4. Make a CSV with a `name` column (optionally `workshop`, `date`) and run:

```bash
python make_certificates.py --config configs/myevent.json private/people.csv
```

Tip: check the first image, adjust the coordinates, and re-run. Existing people keep their IDs, so re-running never breaks QR codes you've already handed out.

## The links list

`links.csv` lists every person with their verification link and direct image link, ready for a mail merge. It stays on your computer (it is outside `site/`, so you don't upload it).

## Publishing the verification page

Upload the contents of `output/<name>/site/` to the folder in `base_url`. The page shows the certificate image with a download button:

```
https://your-site.org/certificates/myevent/index.html
https://your-site.org/certificates/myevent/certs/<ID>.json
https://your-site.org/certificates/myevent/certs/<ID>.png
```

Keep `site/certs/` between runs and when you add more people later: it's the record of what's been issued.

The page works on any static host (GitHub Pages, Netlify, shared hosting). It reads `?id=` from the address and shows "Not verified" if no matching record exists.

## Project layout

```
make_certificates.py     the generator
configs/                 demo.json + example real-event config
verify/index.html        verification page (copied to output)
examples/                demo template and names
fonts/                   demo fonts (SIL OFL), see fonts/README.md
tools/                   demo template drawer, name-page rebuilder, ID importer
shell.nix                NixOS / Nix dev shell
private/                 your templates, names, licensed fonts (git-ignored)
```

## Notes

- The QR code uses error correction level M, with whole-pixel modules for sharp scanning. Keep the QR at least ~140 px on a 2000 px wide template.
- Verification proves a certificate ID is on your list. It doesn't stop someone from copying a real certificate image with its QR, so the page shows the name for comparison.
- Only the name, workshop, date, issuer and the certificate image are published. Don't put sensitive data in the CSV's extra columns.

## License

MIT for the code. Bundled fonts are SIL Open Font License; see `fonts/README.md`.
