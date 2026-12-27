#!/usr/bin/env python3
"""Two screenshots side by side at the same size, each with its label and its width, in one PNG.

    python3 before_after.py before.png after.png --out item-page-before-after.png
    python3 before_after.py a.png b.png --out question.png --labels "Option A" "Option B"
    python3 before_after.py before.png after.png --out pair.png --title "Item page, phone" --note "same data, dark theme"
    python3 before_after.py wide.png narrow.png --out pair.png --scale      # only when a retake is impossible
    python3 before_after.py --selftest

For a redesign (before and after), for a fix (the screen as it was and as it is), and for a question
to the owner (option A and option B). Both images are drawn at their real pixels, top aligned, the
shorter one followed by empty ground: nothing is stretched and nothing is cropped unless
--max-height says so, and then the label says "cut at".

It refuses two images of different widths: a comparison at two sizes shows a difference that is not
there. Retake both at one width. --scale is the way out when a retake is impossible: the wider image
is reduced to the narrower width and its label says so.

The same data and the same theme on both sides are the caller's job: say them in --note.

Pillow only. No network. It writes the one PNG named by --out and nothing else.
"""
import argparse
import os
import sys
import tempfile

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:                                   # said plainly, never a silent skip
    sys.exit("before_after.py needs Pillow (pip install Pillow). Nothing was written.")

GROUND, INK, SOFT, LINE = (255, 255, 255), (17, 17, 17), (95, 107, 122), (214, 219, 226)
PAD = 24


def font(size):
    try:
        return ImageFont.load_default(size=size)       # Pillow 10.1 and later: a scalable default
    except TypeError:
        return ImageFont.load_default()


def text_height(draw, text, f):
    box = draw.textbbox((0, 0), text or "Ag", font=f)
    return box[3] - box[1]


class Refused(Exception):
    pass


def compose(a_path, b_path, out_path, labels=("Before", "After"), title="", note="", scale=False, max_height=0):
    """Write the pair and return (width, height, the two labels as drawn)."""
    a, b = Image.open(a_path).convert("RGB"), Image.open(b_path).convert("RGB")
    drawn = [f"{labels[0]} · {a.width} px", f"{labels[1]} · {b.width} px"]
    if a.width != b.width:
        if not scale:
            raise Refused(f"refused: the two images are {a.width} px and {b.width} px wide. "
                          f"Retake both at one width, or pass --scale to reduce the wider one.")
        w = min(a.width, b.width)
        if a.width > w:
            drawn[0] = f"{labels[0]} · {w} px, reduced from {a.width} px"
            a = a.resize((w, max(1, round(a.height * w / a.width))), Image.LANCZOS)
        else:
            drawn[1] = f"{labels[1]} · {w} px, reduced from {b.width} px"
            b = b.resize((w, max(1, round(b.height * w / b.width))), Image.LANCZOS)
    if max_height:
        for i, im in enumerate((a, b)):
            if im.height > max_height:
                drawn[i] += f", cut at {max_height} px of {im.height}"
        a, b = a.crop((0, 0, a.width, min(a.height, max_height))), b.crop((0, 0, b.width, min(b.height, max_height)))

    w = a.width
    f_label, f_title, f_note = font(max(18, min(32, w // 28))), font(max(20, min(36, w // 24))), font(max(14, min(24, w // 36)))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    head = PAD
    if title:
        head += text_height(probe, title, f_title) + PAD // 2
    if note:
        head += text_height(probe, note, f_note) + PAD // 2
    label_h = text_height(probe, "Ag", f_label)
    top = head + label_h + PAD // 2 + PAD // 2
    width, height = PAD * 3 + w * 2, top + max(a.height, b.height) + PAD

    sheet = Image.new("RGB", (width, height), GROUND)
    draw = ImageDraw.Draw(sheet)
    y = PAD
    if title:
        draw.text((PAD, y), title, fill=INK, font=f_title)
        y += text_height(draw, title, f_title) + PAD // 2
    if note:
        draw.text((PAD, y), note, fill=SOFT, font=f_note)
        y += text_height(draw, note, f_note) + PAD // 2
    for i, (im, text) in enumerate(((a, drawn[0]), (b, drawn[1]))):
        x = PAD + i * (w + PAD)
        draw.text((x, y), text, fill=INK, font=f_label)
        sheet.paste(im, (x, top))
        draw.rectangle((x - 1, top - 1, x + w, top + im.height), outline=LINE)
    sheet.save(out_path, "PNG")
    return width, height, drawn


def selftest():
    passed, failed = 0, []

    def check(name, cond):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failed.append(name)

    with tempfile.TemporaryDirectory() as d:
        def shot(name, size, colour):
            path = os.path.join(d, name)
            Image.new("RGB", size, colour).save(path)
            return path

        before, after = shot("before.png", (400, 800), (200, 60, 60)), shot("after.png", (400, 600), (60, 140, 90))
        wide = shot("wide.png", (800, 400), (60, 60, 200))
        out = os.path.join(d, "pair.png")

        width, height, drawn = compose(before, after, out, title="Item page, phone", note="same data, light theme")
        made = Image.open(out)
        check("one PNG is written", os.path.isfile(out) and made.format == "PNG")
        check("the sheet holds two images of the same width", width == 400 * 2 + PAD * 3 == made.width)
        check("the sheet is as tall as the taller image plus its header", made.height == height > 800)
        check("each label carries its width", drawn == ["Before · 400 px", "After · 400 px"])
        top = height - PAD - 800
        check("the first image is drawn at its real pixels", made.getpixel((PAD + 5, top + 5)) == (200, 60, 60)
              and made.getpixel((PAD + 399, top + 799)) == (200, 60, 60))
        check("the second image is drawn beside it, top aligned", made.getpixel((PAD * 2 + 400 + 5, top + 5)) == (60, 140, 90))
        check("the shorter image is followed by empty ground, not stretched", made.getpixel((PAD * 2 + 400 + 5, top + 700)) == GROUND)

        try:
            compose(before, wide, os.path.join(d, "no.png"))
            refused = ""
        except Refused as e:
            refused = str(e)
        check("two widths are refused", "400 px and 800 px" in refused and not os.path.exists(os.path.join(d, "no.png")))

        width, _, drawn = compose(before, wide, out, scale=True)
        check("with --scale the wider one is reduced and says so", width == 400 * 2 + PAD * 3
              and drawn[1] == "After · 400 px, reduced from 800 px" and drawn[0] == "Before · 400 px")

        _, height, drawn = compose(before, after, out, labels=("Option A", "Option B"), max_height=500)
        check("--max-height cuts and the label says so", "cut at 500 px of 800" in drawn[0] and "cut at 500 px of 600" in drawn[1]
              and drawn[0].startswith("Option A"))
        check("only the file named by --out was written", sorted(os.listdir(d)) == ["after.png", "before.png", "pair.png", "wide.png"])

    for name in failed:
        print(f"FAIL selftest: {name}")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    return not failed


def main():
    p = argparse.ArgumentParser(description="Two screenshots side by side at the same size, in one PNG.")
    p.add_argument("images", nargs="*", help="the first image, then the second")
    p.add_argument("--out", help="the PNG to write")
    p.add_argument("--labels", nargs=2, default=["Before", "After"], metavar=("FIRST", "SECOND"))
    p.add_argument("--title", default="", help="what is shown: the screen and the width")
    p.add_argument("--note", default="", help="what is the same on both sides: the data, the theme")
    p.add_argument("--scale", action="store_true", help="reduce the wider image instead of refusing")
    p.add_argument("--max-height", type=int, default=0, help="cut each image at this many pixels, and say so")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    if len(a.images) != 2 or not a.out:
        p.print_usage()
        return 2
    try:
        width, height, drawn = compose(a.images[0], a.images[1], a.out, tuple(a.labels), a.title, a.note, a.scale, a.max_height)
    except Refused as e:
        print(f"FAIL {e}")
        return 1
    except OSError as e:
        print(f"FAIL not written: {e}")
        return 1
    print(f"ok   {a.out}: {width} x {height} px · {drawn[0]} · {drawn[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
