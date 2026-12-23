"""What a print shop would send back. Knows nothing about Krita, so it can be tested alone.

A Picture has pixels and read(x, y, w, h), which gives the bytes of the flattened picture as Krita stores them."""

import struct
from collections import namedtuple

MM = 25.4
SAFE = 3.0  # mm: texts closer to the cut can lose a piece

SIZES = [
    ("A3", 297, 420), ("A4", 210, 297), ("A5", 148, 210), ("A6, postcard", 105, 148),
    ("US Letter", 215.9, 279.4), ("US comic book", 168.3, 260.4), ("Manga, B6", 128, 182),
    ("Business card, EU", 85, 55), ("Business card, US", 88.9, 50.8), ("Sticker, 5 cm", 50, 50),
    ("Poster, 50 x 70 cm", 500, 700),
    ("Business card, square", 65, 65),
]

Finding = namedtuple("Finding", "kind serious title advice")
# texts: (left, top, right, bottom, words) in pixels
Picture = namedtuple("Picture", "width height ppi model depth profile read texts")


def turned(page, picture):
    """The page lies like the picture"""
    a, b = page
    return (b, a) if (a > b) != (picture.width > picture.height) and a != b else (a, b)


def number(x):
    return f"{x:.1f}".rstrip("0").rstrip(".") if abs(x) < 1000 else f"{x:.0f}"


def size_text(size):
    return f"{number(size[0])} x {number(size[1])} mm"


def pixels(picture, x, y, w, h):
    """A list of (channels from 0 to 1 without alpha, alpha). RGB comes in the order R G B."""
    count = {"RGBA": 4, "CMYKA": 5, "GRAYA": 2}[picture.model]
    code, top = {"U8": ("B", 255), "U16": ("H", 65535), "F16": ("e", 1), "F32": ("f", 1)}[picture.depth]
    data = bytes(picture.read(x, y, w, h))
    values = struct.unpack(f"<{len(data) // struct.calcsize(code)}{code}", data)
    out = []
    for i in range(0, len(values) - count + 1, count):
        c = [v / top for v in values[i:i + count]]
        if picture.model == "RGBA" and code in "BH":  # Krita keeps whole numbers as B G R
            c[0], c[2] = c[2], c[0]
        out.append((tuple(c[:-1]), c[-1]))
    return out


def blank(pixel, model):
    color, alpha = pixel
    if alpha < 0.02:
        return True
    return max(color) < 0.02 if model == "CMYKA" else min(color) > 0.98


def sample(picture, rows=120, across=400):
    """Pixels from the whole picture, in rows with the same distance"""
    out = []
    rows = min(rows, picture.height)
    step = max(1, picture.width // across)
    for i in range(rows):
        y = (2 * i + 1) * picture.height // (2 * rows)
        out += pixels(picture, 0, y, picture.width, 1)[::step]
    return out


def bare_sides(picture, bleed_x, bleed_y):
    """Sides where something is painted up to the cut, but not up to the edge of the file"""
    w, h = picture.width, picture.height
    dx, dy = min(round(bleed_x) + 1, w // 3), min(round(bleed_y) + 1, h // 3)
    lines = {
        "top": ((0, 0, w, 1), (0, dy, w, 1)), "bottom": ((0, h - 1, w, 1), (0, h - 1 - dy, w, 1)),
        "left": ((0, 0, 1, h), (dx, 0, 1, h)), "right": ((w - 1, 0, 1, h), (w - 1 - dx, 0, 1, h)),
    }
    sides = []
    for side, (edge, cut) in lines.items():
        edge, cut = pixels(picture, *edge), pixels(picture, *cut)
        skip = dx if side in ("top", "bottom") else dy  # the corners belong to the other sides
        pairs = list(zip(edge, cut))[skip:len(edge) - skip]
        bare = sum(1 for e, c in pairs if blank(e, picture.model) and not blank(c, picture.model))
        if pairs and bare > 0.02 * len(pairs):
            sides.append(side)
    return sides


def check(picture, page, bleed):
    """page is (width, height) in mm after cutting, bleed the strip around it in mm"""
    out = []

    def add(kind, serious, title, advice):
        out.append(Finding(kind, serious, title, advice))

    trim = turned(page, picture)
    full = (trim[0] + 2 * bleed, trim[1] + 2 * bleed)
    now = (picture.width / picture.ppi * MM, picture.height / picture.ppi * MM)
    wanted = tuple(round(f / MM * 300) for f in full)

    def close(a, b):
        return all(abs(p - q) <= 1 for p, q in zip(a, b))

    has_bleed = close(now, full)
    no_bleed = bool(bleed) and not has_bleed and close(now, trim)
    if no_bleed:
        add("bleed", True, "There is no bleed",
            f"The picture is exactly as big as the finished print. Make the canvas {number(bleed)} mm larger on each side ({size_text(full)}) and paint on into it. Image > Resize Canvas.")
    ppi = min(picture.width / full[0], picture.height / full[1]) * MM if not no_bleed else picture.ppi
    if not has_bleed and not no_bleed:
        add("size", False, f"The file is {size_text(now)}, the print needs {size_text(full)}",
            "It will be scaled. Image > Scale Image To New Size shows both sizes." if bleed == 0 else
            f"That is the finished size and {number(bleed)} mm of bleed on each side. It will be scaled.")
        scale = max(full[0] / picture.width, full[1] / picture.height)
        lost = [picture.width * scale - full[0], picture.height * scale - full[1]]
        if max(lost) > 2:
            add("shape", True, "The picture has another shape than the paper",
                f"When it fills the paper, {number(max(lost))} mm of its {'width' if lost[0] > lost[1] else 'height'} are cut off. Otherwise white strips stay.")
            ppi = MM / scale

    if ppi < 295:
        add("resolution", ppi < 200, f"{ppi:.0f} pixels per inch on paper" + (": it will look blurred" if ppi < 200 else ""),
            f"300 is what print shops ask for. That would be {wanted[0]} x {wanted[1]} pixels. Making a finished picture larger does not bring details back."
            + (" For a poster that is seen from far away, 150 is enough." if min(trim) >= 400 else ""))

    if picture.model not in ("RGBA", "CMYKA", "GRAYA"):
        add("color", True, f"The colour model {picture.model} cannot be printed", "Convert it to RGB or CMYK: Image > Convert Image Color Space.")
        return out

    every = sample(picture)
    if sum(1 for p in every if p[1] < 0.98) > 0.002 * len(every):
        add("transparent", False, "Parts are transparent", "They become the colour of the paper, or black in some programs. Put a filled layer under everything, unless it is a sticker with a cut shape.")

    if has_bleed and bleed:
        sides = bare_sides(picture, bleed / full[0] * picture.width, bleed / full[1] * picture.height)
        if sides:
            add("bleed", True, "The paint stops before the edge: " + ", ".join(sides),
                "Up to the cut it is painted, but the strip outside is empty. A cut that is off by a hair leaves a white line. Paint on to the edge of the canvas.")

    solid = [p[0] for p in every if p[1] > 0.5]
    if picture.model == "RGBA":
        vivid = sum(1 for c in solid if max(c) > 0.85 and max(c) - min(c) > 0.8)
        if solid and vivid > 0.05 * len(solid):
            add("color", False, f"About {100 * vivid / len(solid):.0f}% are glowing colours",
                "Ink cannot shine like a screen, and bright green, blue and pink turn duller. View > Soft Proofing shows roughly how, with the profile of your print shop.")
    elif picture.model == "CMYKA":
        heavy = [sum(c) for c in solid if sum(c) > 3.0]
        if len(heavy) > 0.005 * len(solid):
            add("ink", True, f"Up to {100 * max(heavy):.0f}% ink in one place", "Above 300% the paper gets wet and sticks to the next sheet. Mix dark colours from less ink, for black for example 60 40 40 100.")
    if picture.depth in ("F16", "F32"):
        add("depth", False, "The picture has floating point colours", "Print shops open 8 or 16 bit files. Convert a copy: Image > Convert Image Color Space.")
    if not picture.profile:
        add("profile", False, "There is no colour profile", "Without one, the print shop has to guess what the numbers mean.")

    edge = (((bleed if has_bleed else 0) + SAFE) / full[0] * picture.width if has_bleed else SAFE / trim[0] * picture.width,
            ((bleed if has_bleed else 0) + SAFE) / full[1] * picture.height if has_bleed else SAFE / trim[1] * picture.height)
    near = [t for t in picture.texts if t[0] < edge[0] or t[1] < edge[1] or t[2] > picture.width - edge[0] or t[3] > picture.height - edge[1]]
    if near:
        words = near[0][4].strip()[:30]
        add("text", True, "A text is too close to the cut" if len(near) == 1 else f"{len(near)} texts are too close to the cut",
            (f'"{words}": k' if words else "K") + f"eep {number(SAFE)} mm between texts and the cut.")
    return sorted(out, key=lambda f: not f.serious)


def cut_lines(picture, page, bleed):
    """Where the paper is cut, in pixels: (from left, from top). Empty without a bleed in the file."""
    trim = turned(page, picture)
    x, y = (bleed / (t + 2 * bleed) * p for t, p in zip(trim, (picture.width, picture.height)))
    return ([round(x), round(picture.width - x)], [round(y), round(picture.height - y)]) if bleed else ([], [])
