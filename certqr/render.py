"""Drawing a certificate: name, QR code, ID and optional extra text on the template."""
import functools
import io
import re
import unicodedata

import qrcode
from PIL import Image, ImageColor, ImageDraw, ImageFont, features

from .config import CertqrError, need_file, resolve_cfg, warn

RTL_RE = re.compile(r"[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]")
QR_PAD = 4


@functools.lru_cache(maxsize=512)
def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError as e:
        raise CertqrError(f"Can't read font {path}: {e}")


def _signature(f, ch):
    left, top, right, bottom = f.getbbox(ch)
    im = Image.new("L", (max(1, right - left), max(1, bottom - top)))
    ImageDraw.Draw(im).text((-left, -top), ch, font=f, fill=255)
    return im.size, im.tobytes()


@functools.lru_cache(maxsize=64)
def _notdef(path):
    return _signature(font(path, 40), "\U0010FFFD")      # never in a real font


@functools.lru_cache(maxsize=8192)
def has_glyph(path, ch):
    if ch.isspace() or unicodedata.category(ch) in ("Mn", "Me", "Cf", "Cc"):
        return True
    return _signature(font(path, 40), ch) != _notdef(path)


def missing(path, text):
    """Characters of `text` that the font can't draw (they would show as boxes)."""
    return sorted({ch for ch in text if not has_glyph(path, ch)})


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
                d.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1], fill="black")
    return img


class _Blank(dict):
    def __missing__(self, key):
        return ""


def fill(text, fields):
    try:
        return str(text).format_map(_Blank(fields))
    except (ValueError, IndexError, AttributeError) as e:
        raise CertqrError(f"Bad text template {text!r}: {e}. Use {{name}}, {{date}} etc.; "
                          "write {{ and }} for literal braces.")


def fit(draw, text, path, max_size, max_width, min_size):
    """Largest font size (stepping down by 2) at which `text` fits `max_width`."""
    size = max_size
    while True:
        f = font(path, size)
        if not max_width or draw.textlength(text, font=f) <= max_width or size <= min_size:
            return f
        size -= 2


class Renderer:
    def __init__(self, cfg):
        self.cfg = cfg
        path = need_file(resolve_cfg(cfg, cfg["template"]), "Template")
        try:
            self.template = Image.open(path).convert("RGB")
        except OSError as e:
            raise CertqrError(f"Can't open template {path}: {e}")
        self.name_font = need_file(resolve_cfg(cfg, cfg["name_font"]), "Name font")
        self.name_fallback = (need_file(resolve_cfg(cfg, cfg["name_font_fallback"]), "Fallback name font")
                              if cfg["name_font_fallback"] else None)
        if self.name_fallback:
            font(self.name_fallback, cfg["name_max_size"])
        self.warned = set()
        self.id_font_path = need_file(resolve_cfg(cfg, cfg["id_font"]), "ID font")
        font(self.name_font, cfg["name_max_size"])            # fail early on a bad file
        self.id_font = font(self.id_font_path, cfg["id_size"])
        self.extras = [self._extra(i, e) for i, e in enumerate(cfg["extra_text"], 1)]
        self._rtl_warned = features.check("raqm")

    def _extra(self, i, e):
        where = f"extra_text item {i}"
        if not isinstance(e, dict) or "text" not in e or "pos" not in e:
            raise CertqrError(f"{where} needs at least \"text\" and \"pos\": [x, y]")
        pos = e["pos"]
        if not (isinstance(pos, list) and len(pos) == 2):
            raise CertqrError(f"{where}: \"pos\" must be [x, y]")
        path = (need_file(resolve_cfg(self.cfg, e["font"]), f"Font in {where}")
                if e.get("font") else self.id_font_path)
        color = e.get("color", "#1A1A1A")
        try:
            ImageColor.getrgb(color)
        except ValueError:
            raise CertqrError(f"{where}: {color!r} is not a colour")
        size = int(e.get("size", 32))
        return {"text": e["text"], "pos": (int(pos[0]), int(pos[1])), "font": path, "size": size,
                "min_size": int(e.get("min_size", max(8, size // 2))),
                "max_width": e.get("max_width"), "color": color, "anchor": e.get("anchor", "mm")}

    @property
    def size(self):
        return self.template.size

    def _check_script(self, text):
        if not self._rtl_warned and RTL_RE.search(text):
            self._rtl_warned = True
            warn("some text uses a right-to-left script (Persian/Arabic/Hebrew), but this Pillow "
                 "has no text shaping (libraqm + FriBiDi), so letters may be unjoined or reversed. See "
                 "https://pillow.readthedocs.io/en/stable/installation/building-from-source.html")

    def _check_glyphs(self, path, text, what):
        gone = missing(path, text)
        if gone and (path, text) not in self.warned:
            self.warned.add((path, text))
            warn(f"{what} has no letters for {''.join(gone)!r} in \"{text}\"; they will show as boxes.")
        return gone

    def name_font_for(self, name):
        """name_font, or name_font_fallback when name_font lacks some of the letters."""
        if not missing(self.name_font, name):
            return self.name_font
        if self.name_fallback and not missing(self.name_fallback, name):
            return self.name_fallback
        self._check_glyphs(self.name_fallback or self.name_font, name,
                           "name_font_fallback" if self.name_fallback else "name_font")
        if not self.name_fallback and ("name_hint",) not in self.warned:
            self.warned.add(("name_hint",))
            warn("set \"name_font_fallback\" in the config to a font that has these letters "
                 "(e.g. Vazirmatn or Noto Sans Arabic for Persian/Arabic names).")
        return self.name_fallback or self.name_font

    def render(self, rec, fields=None):
        cfg = self.cfg
        img = self.template.copy()
        d = ImageDraw.Draw(img)
        self._check_script(rec["name"])

        f = fit(d, rec["name"], self.name_font_for(rec["name"]), cfg["name_max_size"],
                cfg["name_max_width"], cfg["name_min_size"])
        d.text(tuple(cfg["name_center"]), rec["name"], font=f, fill=cfg["name_color"], anchor="mm")

        qr = make_qr(f"{cfg['base_url']}?id={rec['id']}", cfg["qr_size"])
        qx, qy = cfg["qr_box"]
        d.rectangle([qx - QR_PAD, qy - QR_PAD, qx + qr.width + QR_PAD - 1, qy + qr.height + QR_PAD - 1],
                    fill="white")
        img.paste(qr, (qx, qy))

        d.text(tuple(cfg["id_pos"]), rec["id"], font=self.id_font, fill=cfg["id_color"],
               anchor="ls")                                   # left end of the baseline

        if self.extras:
            values = {**(fields or {}), **{k: rec.get(k, "") for k in
                                           ("name", "id", "workshop", "date", "issuer")}}
            for e in self.extras:
                text = fill(e["text"], values)
                if text:
                    self._check_script(text)
                    self._check_glyphs(e["font"], text, f"extra_text font {e['font']}")
                    ef = fit(d, text, e["font"], e["size"], e["max_width"], e["min_size"])
                    d.text(e["pos"], text, font=ef, fill=e["color"], anchor=e["anchor"])
        return img

    def preview(self, rec, fields=None, guides=True):
        """A certificate with the layout drawn over it: a pixel grid, the name area,
        the QR box, the ID baseline and every extra_text anchor."""
        img = self.render(rec, fields)
        if not guides:
            return img
        cfg = self.cfg
        w, h = img.size
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        label = font(self.id_font_path, max(12, w // 110))
        step = 100 if w >= 1000 else 50

        def tag(xy, text, color):
            x, y = xy
            box = d.textbbox((x, y), text, font=label)
            d.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill=(255, 255, 255, 210))
            d.text((x, y), text, font=label, fill=color)

        def cross(x, y, color, r=10):
            d.line([(x - r, y), (x + r, y)], fill=color, width=2)
            d.line([(x, y - r), (x, y + r)], fill=color, width=2)

        for x in range(0, w, step):
            strong = x % (step * 5) == 0
            d.line([(x, 0), (x, h)], fill=(0, 110, 255, 110 if strong else 45))
        for y in range(0, h, step):
            strong = y % (step * 5) == 0
            d.line([(0, y), (w, y)], fill=(0, 110, 255, 110 if strong else 45))
        axis = (0, 80, 200, 255)
        for x in range(step, w, step):
            tag((x + 4, 4), str(x), axis)
        for y in range(step, h, step):
            tag((4, y + 4), str(y), axis)

        red, blue, green, orange = (220, 30, 30, 255), (30, 90, 230, 255), (10, 150, 60, 255), (230, 120, 0, 255)

        cx, cy = cfg["name_center"]
        half, hh = cfg["name_max_width"] // 2, int(cfg["name_max_size"] * 0.75)
        d.rectangle([cx - half, cy - hh, cx + half, cy + hh], outline=red, width=3)
        cross(cx, cy, red)
        tag((cx - half, cy - hh - label.size - 8), f"name_center {cx},{cy}  name_max_width {cfg['name_max_width']}", red)

        qr = make_qr(f"{cfg['base_url']}?id={rec['id']}", cfg["qr_size"])
        qx, qy = cfg["qr_box"]
        d.rectangle([qx - QR_PAD, qy - QR_PAD, qx + qr.width + QR_PAD - 1, qy + qr.height + QR_PAD - 1],
                    outline=blue, width=3)
        tag((qx + qr.width + QR_PAD + 6, qy), f"qr_box {qx},{qy}  ({qr.width}px)", blue)

        ix, iy = cfg["id_pos"]
        tw = int(ImageDraw.Draw(img).textlength(rec["id"], font=self.id_font))
        d.line([(ix, iy + 1), (ix + tw, iy + 1)], fill=green, width=3)
        d.ellipse([ix - 5, iy - 5, ix + 5, iy + 5], fill=green)
        tag((ix + tw + 10, iy - label.size), f"id_pos {ix},{iy}", green)

        for i, e in enumerate(self.extras, 1):
            x, y = e["pos"]
            cross(x, y, orange)
            tag((x + 14, y + 6), f"extra_text {i}: {e['text']}", orange)

        out = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        return out


def jpeg_bytes(img, quality=90):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality, subsampling=0)
    return buf.getvalue()
