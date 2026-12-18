#!/usr/bin/env python3
"""Draws the generic demo template (certqr/assets/examples/template.png). Not needed for real use:
export your own blank certificate (no name, no QR, no ID) from Canva or similar."""
from PIL import Image, ImageDraw, ImageFont

W, H = 2000, 1414
NAVY, GREEN, GOLD, GRAY = "#1B2B44", "#12633A", "#C5922E", "#545454"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

img = Image.new("RGB", (W, H), "#E8EAE9")
d = ImageDraw.Draw(img)
d.rectangle([0, 1000, W, H], fill=GREEN)
d.rectangle([0, 754, W, 854], fill=GOLD)
d.rectangle([71, 70, W - 71, 1272], fill="white")
# gold frame: 30 px inside the white panel on every side
for k in (0, 14):
    d.rectangle([101 + k, 100 + k, W - 101 - k, 1242 - k], outline=GOLD, width=2)

def t(xy, s, font, size, fill, anchor="mm"):
    d.text(xy, s, font=ImageFont.truetype(font, size), fill=fill, anchor=anchor)

t((1000, 305), "We are honored to present this", SERIF, 38, NAVY)
t((1000, 415), "Certificate of Completion", SERIF_B, 86, NAVY)
t((1000, 505), "to", SERIF, 36, NAVY)
t((1000, 750), "for successfully completing", SERIF, 38, NAVY)
t((1000, 800), "Introduction to Example Science course,", SERIF, 38, GREEN)
t((1000, 850), "with a duration of 8 hours.", SERIF, 38, NAVY)
t((1000, 910), "January 1, 2026", SERIF, 32, NAVY)
d.line([220, 950, 540, 950], fill=NAVY, width=4)
t((380, 975), "Jane Instructor", SERIF, 30, NAVY)
t((380, 1013), "Instructor", SERIF, 28, GREEN)
d.line([1470, 950, 1790, 950], fill=NAVY, width=4)
t((1630, 975), "John Director", SERIF, 30, NAVY)
t((1630, 1013), "Program Director", SERIF, 28, GREEN)
t((297, 1122), "Verifiable with ID:", SANS, 24, GRAY, anchor="ls")
img.save("certqr/assets/examples/template.png")
