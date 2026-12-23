import pathlib
import struct
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "bleedcheck"))
import checks
from checks import Picture

A6 = (105, 148)


def picture(w, h, paint, ppi=300, model="RGBA", depth="U8", profile="sRGB", texts=()):
    """paint(x, y) gives the channels as Krita has them in memory"""
    code, top = {"U8": ("B", 255), "U16": ("H", 65535), "F32": ("f", 1)}[depth]

    def read(x0, y0, rw, rh):
        return b"".join(struct.pack(f"<{len(c)}{code}", *(round(v * top) if top > 1 else v for v in c))
                        for y in range(y0, y0 + rh) for x in range(x0, x0 + rw) for c in [paint(x, y)])

    return Picture(w, h, ppi, model, depth, profile, read, list(texts))


def px(mm, ppi=300):
    return round(mm / 25.4 * ppi)


GREY = (0.4, 0.45, 0.5, 1)
FULL = (px(111), px(154))


def kinds(p, page=A6, bleed=3):
    return " ".join(f.kind for f in checks.check(p, page, bleed))


def test_ready():
    assert kinds(picture(*FULL, lambda x, y: GREY)) == ""
    assert kinds(picture(FULL[1], FULL[0], lambda x, y: GREY)) == "", "landscape"
    assert kinds(picture(px(105), px(148), lambda x, y: GREY), bleed=0) == ""


def test_no_bleed():
    f = checks.check(picture(px(105), px(148), lambda x, y: GREY), A6, 3)
    assert [x.kind for x in f] == ["bleed"] and "111 x 154 mm" in f[0].advice


def test_resolution():
    f = checks.check(picture(px(111, 72), px(154, 72), lambda x, y: GREY, ppi=72), A6, 3)
    assert f[0].kind == "resolution" and f[0].serious and "72 pixels" in f[0].title and "1311 x 1819" in f[0].advice
    f = checks.check(picture(px(111, 240), px(154, 240), lambda x, y: GREY, ppi=240), A6, 3)
    assert [x.serious for x in f] == [False]


def test_the_number_in_the_file_does_not_matter():
    # Enough pixels, but the file says 72: only a remark
    f = checks.check(picture(*FULL, lambda x, y: GREY, ppi=72), A6, 3)
    assert [(x.kind, x.serious) for x in f] == [("size", False)]


def test_shape():
    f = checks.check(picture(1500, 1500, lambda x, y: GREY), A6, 3)
    assert f[0].kind == "shape" and "43 mm of its width" in f[0].advice


def frame(margin_mm, inside=GREY, outside=(1, 1, 1, 1), sides="ltrb"):
    m = px(margin_mm)
    w, h = FULL

    def paint(x, y):
        out = ("l" in sides and x < m) or ("t" in sides and y < m) or ("r" in sides and x >= w - m) or ("b" in sides and y >= h - m)
        return outside if out else inside
    return paint


def test_paint_stops_in_the_bleed():
    f = checks.check(picture(*FULL, frame(1.5)), A6, 3)
    assert f[0].title == "The paint stops before the edge: top, bottom, left, right"
    f = checks.check(picture(*FULL, frame(1.5, sides="r")), A6, 3)
    assert f[0].title.endswith(": right")
    assert kinds(picture(*FULL, frame(1.5, outside=(0, 0, 0, 0)))) == "bleed transparent"


def test_a_white_margin_is_fine():
    assert kinds(picture(*FULL, frame(10))) == ""


def test_transparent():
    assert kinds(picture(*FULL, lambda x, y: (0, 0, 0, 0) if 300 < x < 600 else GREY)) == "transparent"


def test_glowing_colours():
    # Krita keeps B G R
    f = checks.check(picture(*FULL, lambda x, y: (0, 1, 0, 1) if x < 400 else GREY), A6, 3)
    assert f[0].kind == "color" and "31%" in f[0].title
    assert kinds(picture(*FULL, lambda x, y: (0.2, 0.3, 0.8, 1))) == ""


def test_order_of_the_channels():
    p = picture(1, 1, lambda x, y: (0.2, 0.4, 0.8, 1))
    assert checks.pixels(p, 0, 0, 1, 1)[0][0] == pytest.approx((0.8, 0.4, 0.2), abs=0.01)
    p = picture(1, 1, lambda x, y: (0.2, 0.4, 0.8, 1), depth="F32")
    assert checks.pixels(p, 0, 0, 1, 1)[0][0] == pytest.approx((0.2, 0.4, 0.8))


def test_ink():
    f = checks.check(picture(*FULL, lambda x, y: (0.9, 0.8, 0.8, 0.9, 1) if y < 200 else (0.1, 0.1, 0.1, 0, 1), model="CMYKA"), A6, 3)
    assert f[0].kind == "ink" and "340%" in f[0].title
    assert kinds(picture(*FULL, lambda x, y: (0, 0, 0, 1, 1), model="CMYKA")) == ""


def test_other_files():
    assert kinds(picture(*FULL, lambda x, y: GREY, model="LABA")) == "color"
    assert kinds(picture(*FULL, lambda x, y: GREY, depth="F32")) == "depth"
    assert kinds(picture(*FULL, lambda x, y: GREY, depth="U16")) == ""
    assert kinds(picture(*FULL, lambda x, y: GREY, profile="")) == "profile"
    assert kinds(picture(*FULL, lambda x, y: (0.5, 1), model="GRAYA")) == ""


def test_texts():
    near = (px(4), 500, 600, 560, "Hello")
    ok = (px(8), 500, 600, 560, "Hello")
    f = checks.check(picture(*FULL, lambda x, y: GREY, texts=[near]), A6, 3)
    assert f[0].kind == "text" and f[0].advice.startswith('"Hello": keep 3 mm')
    assert kinds(picture(*FULL, lambda x, y: GREY, texts=[ok])) == ""


def test_cut_lines():
    assert checks.cut_lines(picture(1110, 1540, None), A6, 3) == ([30, 1080], [30, 1510])
    assert checks.cut_lines(picture(1110, 1540, None), A6, 0) == ([], [])


def test_square_business_card_trim_size_and_bleed():
    size = ("Business card, square", 65, 65)
    assert size in checks.SIZES
    trim = size[1:]
    correct = picture(px(71), px(71), lambda x, y: GREY)
    no_bleed = picture(px(65), px(65), lambda x, y: GREY)
    assert not checks.check(correct, trim, 3)
    assert [finding.kind for finding in checks.check(no_bleed, trim, 3)] == ["bleed"]
