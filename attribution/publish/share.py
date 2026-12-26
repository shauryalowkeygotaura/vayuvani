"""
One static page and one preview image per board card: public/r/<id>.html + .png.

WhatsApp and X read Open Graph tags without running JavaScript and do not
accept SVG, so every report needs its own HTML file and a PNG. Posting stays
manual. Text on the image is English only: Pillow's bundled font has no
Devanagari, and the page itself carries both languages.
"""

import html
import os
import re
from typing import Optional

import pandas as pd

from ..config import PUBLIC_DIR
from ..labels import LABELS_EN, LABELS_HI
from .board import LOOK_FOR_EN, LOOK_FOR_HI

SITE = os.getenv("KAUN_SITE_URL", "https://shauryalowkeygotaura.github.io/vayuvani").rstrip("/")
ID_RE = re.compile(r"^[0-9a-f]{16}$")
W, H = 1200, 630
INK, HAZE, PAPER, HOT = "#16202b", "#8796a5", "#e9edf1", "#c8361d"
STATUS_EN = {"open": "Open", "repeated": "Repeated", "quiet": "Quiet for 7 days"}


def when(card: dict) -> str:
    s, e = (pd.Timestamp(card[k]).tz_convert("Asia/Kolkata") for k in ("start", "end"))
    if s == e:
        return f"{s:%d %b %Y}"
    return f"{s:%d %b}, {s:%H:%M} to {e:%H:%M} IST" if s.date() == e.date() else f"{s:%d %b %H:%M} to {e:%d %b %H:%M} IST"


def headline(card: dict) -> str:
    place = re.sub(r"\s+-\s+[A-Z]{3,6}$", "", card["place"])   # drop the operator: "- DPCC" reads like the culprit
    return f"PM2.5 spike near {place}" if card["kind"] == "spike" \
        else f"People reported {LABELS_EN[card['source']]} {card['place'].lower()}"


def image(card: dict, path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)

    def font(size):
        return ImageFont.load_default(size)

    lines = [""]
    for word in headline(card).split():   # wrap to the image width
        trial = f"{lines[-1]} {word}".strip()
        if d.textlength(trial, font=font(50)) <= W - 120:
            lines[-1] = trial
        else:
            lines.append(word)
    y = 56
    for line in lines:
        d.text((60, y), line, font=font(50), fill=INK)
        y += 60
    d.text((60, y + 8), when(card), font=font(28), fill="#4c5a68")

    pts = [h for h in card["hourly"] if h["v"] is not None]
    if len(pts) >= 2:
        x0, x1, y0, y1 = 60, 760, 540, 300
        top = max(max(h["v"], h["b"] or 0) for h in pts) or 1

        def xy(i, v):
            return x0 + (x1 - x0) * i / (len(pts) - 1), y0 - (y0 - y1) * v / top
        base = [xy(i, h["b"]) for i, h in enumerate(pts) if h["b"] is not None]
        seen = [xy(i, h["v"]) for i, h in enumerate(pts)]
        d.polygon([(x0, y0), *seen, (x1, y0)], fill="#f0cdc5")
        if len(base) >= 2:
            d.line(base, fill=HAZE, width=5)
        d.line(seen, fill=HOT, width=7, joint="curve")
    elif card["peak"] and card["usual"]:   # a one-hour spike has no curve: compare two bars
        full = 640 / max(card["peak"], card["usual"])
        for y0, label, v, fill in ((300, "Usual for the hour", card["usual"], HAZE), (420, "This spike", card["peak"], HOT)):
            d.text((60, y0), label, font=font(26), fill=INK)
            d.rectangle((60, y0 + 40, 60 + full * v, y0 + 84), fill=fill)
    if card["peak"] is not None:
        d.text((820, 280), f"{card['peak']:.0f}", font=font(120), fill=HOT)
        d.text((820, 412), "peak PM2.5, ug/m3", font=font(26), fill=INK)
        if card["usual"]:
            d.text((820, 448), f"usual for the hour: {card['usual']:.0f}", font=font(26), fill="#4c5a68")
    d.text((60, 570), f"Possible source: {LABELS_EN[card['source']]} (unverified guess)   |   Kaun?, VayuVani",
           font=font(26), fill="#4c5a68")
    im.save(path, optimize=True)


def page(card: dict) -> str:
    e = lambda s: html.escape(str(s), quote=True)  # noqa: E731
    title, src = headline(card), card["source"]
    desc = f"{when(card)}. " + (f"PM2.5 peaked at {card['peak']:.0f} against a usual {card['usual']:.0f}. "
                                if card["peak"] is not None and card["usual"] else "") + \
        f"Possible source: {LABELS_EN[src]} (unverified guess). For {card['agency']} to check."
    url = f"{SITE}/r/{card['id']}.html"
    sites = "".join(
        f'<li><a href="https://www.google.com/maps?q={float(c["lat"])},{float(c["lon"])}" rel="noopener">{e(c["name"])}</a>, '
        f'{e(c["type"])}, {e(c["km"])} km</li>' for c in card["sites"] if c.get("lat") and c.get("lon"))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | Kaun?</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(SITE)}/r/{card['id']}.png">
<meta property="og:image:width" content="{W}">
<meta property="og:image:height" content="{H}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="../kaun.css">
</head>
<body class="single">
<main class="wrap">
<p><a href="../reports.html">All reports</a></p>
<h1>{e(title)}</h1>
<p class="muted">{e(desc)}</p>
<img src="{card['id']}.png" width="{W}" height="{H}" alt="PM2.5 during the spike against the usual level for those hours">
<h2>What to look for</h2>
<p>{e(LOOK_FOR_EN[src])}</p>
<p lang="hi">{e(LABELS_HI[src])}: {e(LOOK_FOR_HI[src])}</p>
{f'<h2>Places of this type nearby</h2><p>From OpenStreetMap. Listed as places to check, not as the cause.</p><ul>{sites}</ul>' if sites else ''}
<p class="muted">Status when published: {e(STATUS_EN[card['status']])}. This is an estimate from station readings and wind. It cannot identify a specific emitter.</p>
</main>
</body>
</html>
"""


def write(cards: list[dict], root: Optional[str] = None) -> int:
    d = os.path.join(root or PUBLIC_DIR, "r")
    os.makedirs(d, exist_ok=True)
    n = 0
    for c in cards:
        if not ID_RE.fullmatch(str(c["id"])):   # whitelist: the id becomes a file name
            continue
        image(c, os.path.join(d, f"{c['id']}.png"))
        with open(os.path.join(d, f"{c['id']}.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(c))
        n += 1
    return n
