#!/usr/bin/env python3
"""Render the Chaplincoded Instagram feed.

Reads content/bank.json, prepares the 12 real Charlie Chaplin film stills,
renders 1080x1350 JPEG posts, writes public/data/feed.json and
public/data/plan.json, and builds contact sheets for review.

Usage:
    .venv/bin/python scripts/render.py
    .venv/bin/python scripts/render.py --start 2026-12-26 --no-bases
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "assets" / "raw"
BASE_DIR = ROOT / "assets" / "base"
FONT_DIR = ROOT / "assets" / "fonts"
BANK_PATH = ROOT / "content" / "bank.json"
PUBLIC_DIR = ROOT / "public"
POSTS_DIR = PUBLIC_DIR / "posts"
DATA_DIR = PUBLIC_DIR / "data"
PREVIEW_DIR = ROOT / "preview"

W, H = 1080, 1350
S = 2  # supersampling for the note card

CREAM = "#F4ECDD"
WHITE = "#FFFDF8"
INK = "#151412"
MUTED = "#776F63"
ACCENT = "#EE5A2A"
ACCENT_SOFT = "#FFA078"
ORANGE = "#FF6B3D"

SLOTS = [
    {"index": 0, "time": "07:00", "label": "MORNING MOTIVATION", "name": "Morning"},
    {"index": 1, "time": "10:00", "label": "SELF IMPROVEMENT", "name": "Mid-morning"},
    {"index": 2, "time": "12:30", "label": "MIND & MOOD", "name": "Lunch"},
    {"index": 3, "time": "16:00", "label": "LOVE & PEOPLE", "name": "Afternoon"},
    {"index": 4, "time": "19:00", "label": "BETTER YOUR LIFE", "name": "Evening"},
    {"index": 5, "time": "21:30", "label": "NIGHT TALK", "name": "Night"},
]

SCENES = [
    "soldier", "kid_street", "circus_box", "cabin_crate",
    "circus_close", "kid_doorstep", "kid_walk", "circus_pair",
    "immigrant", "kid_corner", "tightrope", "cabin_bench",
]

# Custom 4:5 crop per scene, as fractions of the source image. The default
# crop centres the photo; add a crop here when Chaplin sits off-centre.
SCENE_CROPS: dict[str, tuple[float, float, float, float]] = {
    "circus_close": (0.43, 0.0, 0.985, 1.0),
    "circus_pair": (0.44, 0.0, 0.995, 1.0),
    "immigrant": (0.03, 0.0, 0.63, 1.0),
    "tightrope": (0.26, 0.0, 0.84, 1.0),
    "cabin_bench": (0.06, 0.0, 0.663, 1.0),
}

_font_cache: dict[tuple[str, int, str], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    key = (kind, size, weight)
    if key not in _font_cache:
        if kind == "serif":
            f = ImageFont.truetype(str(FONT_DIR / "InstrumentSerif-Regular.ttf"), size)
        else:
            f = ImageFont.truetype(str(FONT_DIR / "Inter.ttf"), size)
            try:
                f.set_variation_by_name(weight)
            except Exception:
                pass
        _font_cache[key] = f
    return _font_cache[key]


def prep_bases(force: bool = False) -> None:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    for scene in SCENES:
        src = RAW_DIR / f"{scene}.jpg"
        dst = BASE_DIR / f"{scene}.jpg"
        if not src.exists():
            raise SystemExit(f"Missing base scene: {src}")
        if dst.exists() and not force and dst.stat().st_mtime >= src.stat().st_mtime:
            continue
        with Image.open(src) as im:
            # Keep every still black-and-white, like the films they come from.
            im = ImageOps.autocontrast(ImageOps.grayscale(ImageOps.exif_transpose(im)), cutoff=1).convert("RGB")
            crop = SCENE_CROPS.get(scene)
            if crop:
                bw, bh = im.size
                x0, y0, x1, y1 = crop
                im = im.crop((round(x0 * bw), round(y0 * bh), round(x1 * bw), round(y1 * bh)))
            # 4:5 feed crop that keeps faces a little above centre.
            im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, 0.47))
            im.save(dst, "JPEG", quality=93, optimize=True, progressive=True, subsampling=0)
        print(f"base  {scene}")


# ---------- text layout ----------

def styled_words(text: str, highlight: str) -> list[tuple[str, bool]]:
    lo = text.lower()
    hl = highlight.lower().strip() if highlight else ""
    start = lo.find(hl) if hl else -1
    end = start + len(hl) if start >= 0 else -1
    words: list[tuple[str, bool]] = []
    for m in re.finditer(r"\S+", text):
        a, b = m.span()
        marked = start >= 0 and a < end and b > start
        words.append((m.group(0), marked))
    return words


def word_width(draw: ImageDraw.ImageDraw, word: tuple[str, bool], f: ImageFont.FreeTypeFont) -> float:
    return draw.textlength(word[0], font=f)


def greedy_lines(draw, words, f, max_w: float) -> list[list[tuple[str, bool]]]:
    lines: list[list[tuple[str, bool]]] = []
    line: list[tuple[str, bool]] = []
    width = 0.0
    space = draw.textlength(" ", font=f)
    for word in words:
        ww = word_width(draw, word, f)
        if line and width + space + ww > max_w:
            lines.append(line)
            line, width = [], 0.0
        line.append(word)
        width += (space if len(line) > 1 else 0.0) + ww
    if line:
        lines.append(line)
    return lines


def line_width(draw, line, f) -> float:
    space = draw.textlength(" ", font=f)
    return sum(word_width(draw, w, f) for w in line) + space * max(0, len(line) - 1)


def balanced_lines(draw, words, f, max_w: float):
    greedy = greedy_lines(draw, words, f, max_w)
    if len(greedy) <= 1:
        return greedy
    lo, hi = max_w * 0.45, max_w
    for _ in range(16):
        mid = (lo + hi) / 2
        if len(greedy_lines(draw, words, f, mid)) > len(greedy):
            lo = mid
        else:
            hi = mid
    return greedy_lines(draw, words, f, hi)


def fit_quote(draw, text: str, highlight: str, kind: str, weight: str,
              max_w: float, max_h: float, start: int, floor: int, lh: float,
              balance: bool = True):
    words = styled_words(text, highlight)
    size = start
    while True:
        f = font(kind, size, weight)
        lines = balanced_lines(draw, words, f, max_w) if balance else greedy_lines(draw, words, f, max_w)
        total_h = len(lines) * size * lh
        widest = max(line_width(draw, ln, f) for ln in lines)
        if (total_h <= max_h and widest <= max_w + 0.5) or size <= floor:
            return f, lines, size
        size -= 2


def draw_quote(draw: ImageDraw.ImageDraw, lines, f, x: float, y: float, size: int, lh: float,
               base_col: str, accent_col: str) -> float:
    space = draw.textlength(" ", font=f)
    step = size * lh
    for line in lines:
        cx = x
        for word, marked in line:
            draw.text((cx, y), word, font=f, fill=accent_col if marked else base_col)
            cx += draw.textlength(word, font=f) + space
        y += step
    return y


# ---------- photo helpers ----------

def bottom_gradient(alpha_top: int = 0, alpha_bottom: int = 225, start_y: int = 480) -> Image.Image:
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = grad.load()
    span = H - start_y
    for y in range(start_y, H):
        t = (y - start_y) / span
        a = int(alpha_top + (alpha_bottom - alpha_top) * (t ** 1.35))
        for x in range(W):
            px[x, y] = (8, 8, 10, a)
    return grad


def top_gradient() -> Image.Image:
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = grad.load()
    for y in range(0, 180):
        a = int(112 * (1 - y / 180) ** 1.6)
        for x in range(W):
            px[x, y] = (8, 8, 10, a)
    return grad


def brand_pill(base: Image.Image) -> None:
    """Small consistent handle chip at the top-left of every photo."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font("sans", 28, "Bold")
    label = "@chaplincoded"
    text_w = d.textlength(label, font=f)
    x, y, h = 44, 38, 52
    pill_w = int(26 + 18 + text_w + 24)
    # soft shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 2, y + 7, x + pill_w + 2, y + h + 9], 26, fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    base.alpha_composite(sh)
    d.rounded_rectangle([x, y, x + pill_w, y + h], 26, fill=(12, 13, 14, 168))
    d.ellipse([x + 20, y + 20, x + 32, y + 32], fill=ORANGE)
    d.text((x + 43, y + 12), label, font=f, fill=(247, 240, 229, 245))
    base.alpha_composite(layer)


def credit_label(concept: dict) -> str:
    """Footer credit: real Chaplin lines name the source; originals are marked as ours."""
    source = (concept.get("source") or SLOTS[concept["slot"]]["label"]).strip()
    upper = source.upper()
    if upper == "CHAPLINCODED ORIGINAL":
        return "THE TRAMP · CHAPLINCODED ORIGINAL"
    if upper.startswith("CHARLIE CHAPLIN"):
        return source
    return f"CHARLIE CHAPLIN · {source}"


def category_pill(d: ImageDraw.ImageDraw, x: float, y: float, label: str, size: int = 23, fill: str = ACCENT) -> None:
    f = font("sans", size, "Bold")
    tw = d.textlength(label, font=f)
    h = int(size * 1.9)
    w = int(tw + size * 1.55)
    d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=fill)
    bbox = d.textbbox((0, 0), label, font=f)
    text_h = bbox[3] - bbox[1]
    d.text((x + (w - tw) / 2, y + (h - text_h) / 2 - bbox[1]), label, font=f, fill="#FFF9F0")


def note_card(concept: dict, kind: str = "sans") -> Image.Image:
    """Build a crisp, straight modern reminder card at 2x and return it at 1x."""
    cw, ch = 972, 474  # at 1x
    Wc, Hc = cw * S, ch * S
    pad_x = 56 * S

    card = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    radius = 24 * S
    d.rounded_rectangle([0, 10 * S, Wc - 1, Hc - 1], radius, fill=(0, 0, 0, 70))
    d.rounded_rectangle([0, 0, Wc - 1, Hc - 12 * S], radius, fill=WHITE)
    d.rounded_rectangle([0, 0, Wc - 1, Hc - 12 * S], radius, outline=(228, 219, 205, 255), width=2 * S)

    top = 42 * S
    label = SLOTS[concept["slot"]]["label"]
    category_pill(d, pad_x, top, label, 23 * S)
    chip_h = int(23 * S * 1.9)
    tag = "DAILY REMINDER"
    ft = font("sans", 19 * S, "Bold")
    d.text((Wc - pad_x - d.textlength(tag, font=ft), top + 12 * S), tag, font=ft, fill=MUTED)

    quote_top = top + chip_h + 28 * S
    foot_y = Hc - 86 * S
    inner_w = Wc - 2 * pad_x
    inner_h = foot_y - 26 * S - quote_top
    f, lines, size = fit_quote(d, concept["quote"], concept.get("highlight", ""), "sans", "ExtraBold",
                               inner_w, inner_h, 70 * S, 44 * S, 1.12, balance=True)
    total_h = len(lines) * size * 1.12
    y = quote_top + max(0, (inner_h - total_h) / 2)
    draw_quote(d, lines, f, pad_x, y, size, 1.12, INK, ACCENT)

    # footer inside the card
    d.line([(pad_x, foot_y - 16 * S), (Wc - pad_x, foot_y - 16 * S)], fill=(224, 215, 200, 255), width=2 * S)
    ff = font("sans", 21 * S, "Bold")
    d.ellipse([pad_x, foot_y + 5 * S, pad_x + 12 * S, foot_y + 17 * S], fill=ACCENT)
    d.text((pad_x + 24 * S, foot_y - 1 * S), "@chaplincoded", font=ff, fill=MUTED)
    credit = credit_label(concept)
    d.text((Wc - pad_x - d.textlength(credit, font=ff), foot_y - 1 * S), credit, font=ff, fill=MUTED)

    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 120), (0, 0), card.getchannel("A"))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18 * S))
    out = Image.new("RGBA", (Wc + 80 * S, Hc + 84 * S), (0, 0, 0, 0))
    out.alpha_composite(shadow, (40 * S, 50 * S))
    out.alpha_composite(card, (40 * S, 34 * S))
    return out.resize((out.width // S, out.height // S), Image.LANCZOS)


def bare_text(base: Image.Image, concept: dict, kind: str = "sans") -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, max_w = 66, W - 132
    max_h = 350
    f, lines, size = fit_quote(d, concept["quote"], concept.get("highlight", ""), "sans", "ExtraBold",
                               max_w, max_h, 82, 50, 1.10, balance=True)
    lh = 1.10
    total_h = len(lines) * size * lh
    start_y = max(800, 1180 - total_h)
    chip_top = start_y - 60
    label = SLOTS[concept["slot"]]["label"]
    category_pill(d, x, chip_top, label, 22)
    tag = "DAILY REMINDER"
    tf = font("sans", 20, "Bold")
    d.text((W - x - d.textlength(tag, font=tf), chip_top + 12), tag, font=tf, fill=(245, 238, 227, 200))
    draw_quote(d, lines, f, x, start_y, size, lh, "#FFF8ED", ACCENT_SOFT)
    # bottom credit
    bf = font("sans", 22, "Bold")
    d.text((x, 1288), "@chaplincoded", font=bf, fill=(245, 238, 227, 210))
    credit = credit_label(concept)
    d.text((W - x - d.textlength(credit, font=bf), 1288), credit, font=bf, fill=(245, 238, 227, 210))
    base.alpha_composite(layer)


def render_post(concept: dict, out_path: Path) -> None:
    scene = concept["scene"]
    base_path = BASE_DIR / f"{scene}.jpg"
    with Image.open(base_path) as im:
        photo = im.convert("RGBA")
    photo.alpha_composite(top_gradient())
    photo.alpha_composite(bottom_gradient(0, 228 if concept["style"].startswith("note") else 246, 430))
    brand_pill(photo)

    if concept["style"] == "bare_sans":
        bare_text(photo, concept, "sans")
    elif concept["style"] == "bare_serif":
        bare_text(photo, concept, "serif")
    else:
        kind = "serif" if concept["style"].endswith("serif") else "sans"
        card = note_card(concept, kind)
        cx, cy = 540, 1004  # centre of the reminder card
        photo.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))

    final = photo.convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, "JPEG", quality=92, optimize=True, progressive=True, subsampling=0)


def thumb(path: Path, size: tuple[int, int]) -> Image.Image:
    with Image.open(path) as im:
        return ImageOps.fit(im.convert("RGB"), size, Image.LANCZOS)


def contact_sheet(paths: list[Path], cols: int, out_path: Path, cell: tuple[int, int], gap: int = 18) -> None:
    cw, ch = cell
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGB", (cols * cw + (cols + 1) * gap, rows * ch + (rows + 1) * gap), "#141312")
    for i, p in enumerate(paths):
        if not p.exists():
            continue
        r, c = divmod(i, cols)
        sheet.paste(thumb(p, cell), (gap + c * (cw + gap), gap + r * (ch + gap)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=90, optimize=True)


def slug(concept: dict) -> str:
    return f"d{concept['day']}s{concept['slot'] + 1}"


def build(start: date, do_bases: bool = True) -> None:
    if do_bases:
        prep_bases()
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    concepts = sorted(bank["concepts"], key=lambda c: (c["day"], c["slot"]))
    if len(concepts) != 42:
        raise SystemExit(f"Expected 42 concepts (7 days x 6), found {len(concepts)}")

    tz_name = "Asia/Kolkata"
    tz = ZoneInfo(tz_name)
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    feed_posts = []
    plan_posts = []
    rendered_paths = []
    for c in concepts:
        pid = slug(c)
        out = POSTS_DIR / f"{pid}.jpg"
        render_post(c, out)
        rendered_paths.append(out)
        d = start + timedelta(days=c["day"] - 1)
        slot = SLOTS[c["slot"]]
        hh, mm = map(int, slot["time"].split(":"))
        local_dt = datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)
        post = {
            "id": pid,
            "day": c["day"],
            "slot": c["slot"],
            "date": d.isoformat(),
            "weekday": d.strftime("%A"),
            "time": slot["time"],
            "iso": local_dt.isoformat(),
            "utc": local_dt.astimezone(ZoneInfo("UTC")).isoformat().replace("+00:00", "Z"),
            "label": slot["label"],
            "slotName": slot["name"],
            "quote": c["quote"],
            "highlight": c.get("highlight", ""),
            "source": c.get("source", ""),
            "caption": c["caption"].strip(),
            "alt": c["alt"],
            "image": f"/posts/{pid}.jpg",
            "style": c["style"],
            "scene": c["scene"],
            "status": "ready",
        }
        feed_posts.append(post)
        plan_posts.append({
            "id": pid,
            "format": "image",
            "media": [f"../posts/{pid}.jpg"],
            "caption": post["caption"],
            "alt": [post["alt"]],
            "targets": [{"account": "main", "at": f"{d.isoformat()}T{slot['time']}"}],
        })

    days = []
    for day_no in range(1, 8):
        d = start + timedelta(days=day_no - 1)
        days.append({
            "day": day_no,
            "date": d.isoformat(),
            "weekday": d.strftime("%A"),
            "posts": [p for p in feed_posts if p["day"] == day_no],
        })

    feed = {
        "brand": bank["brand"],
        "timezone": tz_name,
        "campaignStart": start.isoformat(),
        "generatedAt": datetime.now(tz).isoformat(timespec="seconds"),
        "slots": SLOTS,
        "days": days,
        "posts": feed_posts,
    }
    (DATA_DIR / "feed.json").write_text(json.dumps(feed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    plan = {
        "brand": {"name": bank["brand"]["name"], "handle": bank["brand"]["handle"]},
        "timezone": tz_name,
        "accounts": {
            "main": {
                "handle": bank["brand"]["handle"],
                "timezone": tz_name,
                "times": [s["time"] for s in SLOTS],
            }
        },
        "posts": plan_posts,
    }
    (DATA_DIR / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    contact_sheet(rendered_paths[:6], 3, PREVIEW_DIR / "today-grid.jpg", (360, 450))
    contact_sheet(rendered_paths, 7, PREVIEW_DIR / "week-grid.jpg", (198, 248), gap=12)
    for day_no in range(1, 8):
        paths = [POSTS_DIR / f"{p['id']}.jpg" for p in feed_posts if p["day"] == day_no]
        contact_sheet(paths, 3, PREVIEW_DIR / f"day-{day_no}.jpg", (360, 450))
    print(f"Rendered {len(feed_posts)} posts for {start.isoformat()} to {(start + timedelta(days=6)).isoformat()}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", default="2026-12-27", help="first campaign date (YYYY-MM-DD); defaults to the first full day in IST")
    ap.add_argument("--no-bases", action="store_true", help="skip preparing base scenes")
    ap.add_argument("--force-bases", action="store_true", help="re-crop all base scenes")
    args = ap.parse_args()
    start = date.fromisoformat(args.start)
    if args.force_bases:
        prep_bases(force=True)
    build(start, do_bases=not args.no_bases)


if __name__ == "__main__":
    main()
