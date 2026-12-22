"""Draws an example: a postcard whose paint stops before the edge on two sides."""
import sys

from PIL import Image, ImageDraw

W, H = 1819, 1311
S = 2
im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)


def box(x0, y0, x1, y1, c):
    d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=c)


def ball(x, y, r, c):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=c)


right, bottom = W - 16, H - 20
box(0, 0, right, bottom, (244, 214, 160, 255))
ball(1290, 470, 210, (214, 84, 52, 255))
d.polygon([(p[0] * S, p[1] * S) for p in [(0, 820), (330, 520), (600, 760), (900, 430), (1330, 800), (1560, 640), (right, 830), (right, bottom), (0, bottom)]], fill=(78, 110, 120, 255))
d.polygon([(p[0] * S, p[1] * S) for p in [(0, 1010), (420, 800), (880, 980), (1300, 860), (right, 1040), (right, bottom), (0, bottom)]], fill=(38, 62, 74, 255))
for x, h in ((180, 210), (260, 270), (350, 190), (1500, 240), (1590, 300), (1680, 220)):
    d.polygon([(x * S, (1090 - h) * S), ((x - 48) * S, 1110 * S), ((x + 48) * S, 1110 * S)], fill=(20, 36, 44, 255))
im.resize((W, H), Image.LANCZOS).save(sys.argv[1], dpi=(300, 300))
