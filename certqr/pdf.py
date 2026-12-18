"""A tiny streaming PDF writer: one JPEG image per page, page sized to the image.

Written by hand so a 500-page print file never needs 500 images in memory at once."""

MM_TO_PT = 72 / 25.4


class PdfWriter:
    def __init__(self, path, long_side_mm=297.0):
        self.path = path
        self.long_side_pt = long_side_mm * MM_TO_PT
        self.f = open(path, "wb")
        self.f.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        self.offsets = {}
        self.next = 3                      # 1 = catalog, 2 = page tree (written last)
        self.kids = []

    def _obj(self, num, body):
        self.offsets[num] = self.f.tell()
        self.f.write(b"%d 0 obj\n" % num + body + b"\nendobj\n")

    def add_jpeg(self, data, width, height):
        scale = self.long_side_pt / max(width, height)
        pw, ph = width * scale, height * scale
        img, content, page = self.next, self.next + 1, self.next + 2
        self.next += 3
        self._obj(img, b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB "
                       b"/BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n"
                  % (width, height, len(data)) + data + b"\nendstream")
        ops = b"q %.3f 0 0 %.3f 0 0 cm /Im0 Do Q" % (pw, ph)
        self._obj(content, b"<< /Length %d >>\nstream\n" % len(ops) + ops + b"\nendstream")
        self._obj(page, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.3f %.3f] "
                        b"/Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>"
                  % (pw, ph, img, content))
        self.kids.append(page)

    def close(self):
        kids = b" ".join(b"%d 0 R" % k for k in self.kids)
        self._obj(2, b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(self.kids)))
        self._obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        xref = self.f.tell()
        self.f.write(b"xref\n0 %d\n0000000000 65535 f \n" % self.next)
        for i in range(1, self.next):
            self.f.write(b"%010d 00000 n \n" % self.offsets[i])
        self.f.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (self.next, xref))
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is None:
            self.close()
        else:
            self.f.close()
