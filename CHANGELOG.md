# Changelog

## 1.1.0

- Point-and-click web tool: live preview where you drag the name, QR code and ID into place, resize the name box and QR code, load CSV/Excel lists or type names, edit names in place, extra text, fonts, undo/redo, and a ZIP download with the website, images, PDFs and the project.
- Runs fully in the browser (nothing uploaded) and remembers your work. Hosted on GitHub Pages, or `certqr gui` opens it in its own window, offline.
- The ZIP is a command-line project folder: `certqr make` in it keeps the same IDs, and the web tool can open folders made by the command line.

## 1.0.0

- Installable package with a `certqr` command (`pip install git+…`, `pipx`, `nix run`).
- `certqr init` sets up a ready-to-run event folder (config, list, example template, fonts).
- `certqr preview` draws one certificate with a pixel grid and the name / QR / ID boxes, using the longest name in the list.
- `certqr make --pdf`: one PDF per person and `all-certificates.pdf` for printing (A4, A3, A5, Letter, Legal or custom size).
- `certqr serve` to check the website locally; `certqr list` to look up issued certificates; `certqr import-ids` replaces `tools/import_links.py`.
- IDs are saved straight into the list's `id` column (`"write_ids": true`), so one file stays the master list.
- Lists: Excel `.xlsx`, CSV with any delimiter or Windows encoding, case-insensitive headers, `first name` + `last name` columns.
- `extra_text`: more text per person (grade, session date…) from any column.
- Names in other scripts: warns about letters a font lacks; `name_font_fallback` draws those names with a second font. File names and download names keep non-Latin letters.
- Config checks with clear messages: JSON errors with line numbers, misspelled keys, bad colours or positions, example `base_url` still set.
- Verification page hides empty fields.
- Tests (pytest) on Linux, macOS and Windows in CI.
- `make_certificates.py` still works as before.
