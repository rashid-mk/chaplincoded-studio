#!/usr/bin/env python3
"""Generate one day (6 posts) of Chaplincoded content.

Order of sources:
1. content/live/<date>.json, if this date was already generated.
2. The next 6 curated reminders from content/bank.json. Each entry is either a
   real Charlie Chaplin line with its film, book, interview or song source, or
   an original Tramp reminder marked CHAPLINCODED ORIGINAL.

The six images are rendered into public/posts/<date>-s1.jpg ... and the day is
added to public/data/live.json so the dashboard and the publisher can see it.

Usage:
    .venv/bin/python scripts/generate_day.py
    .venv/bin/python scripts/generate_day.py --date 2027-01-03 --use-bank
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402

BANK_PATH = ROOT / "content" / "bank.json"
LIVE_CONTENT_DIR = ROOT / "content" / "live"
STATE_PATH = ROOT / "content" / "state.json"
LIVE_JSON = ROOT / "public" / "data" / "live.json"
TZ_NAME = "Asia/Kolkata"
TZ = ZoneInfo(TZ_NAME)

SCENES_BY_SLOT = {
    0: ["soldier", "kid_street"],
    1: ["circus_box", "cabin_crate"],
    2: ["circus_close", "kid_doorstep"],
    3: ["kid_walk", "circus_pair"],
    4: ["immigrant", "kid_corner"],
    5: ["tightrope", "cabin_bench"],
}
STYLES = ["note_sans", "bare_sans"]


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def validate_concepts(concepts: list[dict]) -> list[dict]:
    if not isinstance(concepts, list) or len(concepts) != 6:
        raise ValueError("expected exactly 6 concepts")
    by_slot = {}
    clean = []
    for c in concepts:
        if not isinstance(c, dict):
            raise ValueError("concept is not an object")
        slot = int(c.get("slot", -1))
        if slot not in SCENES_BY_SLOT or slot in by_slot:
            raise ValueError(f"bad or duplicate slot: {slot}")
        scene = c.get("scene")
        if scene not in SCENES_BY_SLOT[slot]:
            raise ValueError(f"scene {scene!r} does not fit slot {slot}")
        style = c.get("style") or "note_sans"
        if style not in STYLES:
            raise ValueError(f"unknown style: {style}")
        quote = str(c.get("quote", "")).strip()
        source = str(c.get("source", "")).strip()
        caption = str(c.get("caption", "")).strip()
        alt = str(c.get("alt", "")).strip()
        if not quote or len(quote) > 125 or not source or not caption or not alt:
            raise ValueError("quote, source, caption and alt are required; quote must be under 126 characters")
        if source.upper() == "CHAPLINCODED ORIGINAL" and "charlie chaplin said" in caption.lower():
            raise ValueError("an original Tramp line must not be credited to Charlie Chaplin")
        if len(caption) > 2200:
            raise ValueError("caption is over 2,200 characters")
        tags = re.findall(r"(?<!\w)#\w+", caption)
        if len(tags) > 5:
            raise ValueError(f"caption has {len(tags)} hashtags; the limit is 5")
        first = caption.split("\n")[0].strip()
        if len(first) > 125:
            raise ValueError("caption first line is too long for the 125-character feed fold")
        if "—" in caption or "–" in caption:
            raise ValueError("caption contains a long dash")
        alt_clean = alt if alt.lower().startswith("photo") or alt.lower().startswith("a ") else alt
        clean.append({
            "slot": slot,
            "scene": scene,
            "style": style,
            "quote": quote,
            "highlight": str(c.get("highlight", "")).strip(),
            "source": source,
            "caption": caption,
            "alt": alt_clean,
        })
        by_slot[slot] = True
    if sorted(by_slot) != [0, 1, 2, 3, 4, 5]:
        raise ValueError("slots 0 to 5 are required")
    return sorted(clean, key=lambda c: c["slot"])


def bank_concepts(cursor: int) -> tuple[list[dict], int]:
    bank = load_json(BANK_PATH, {"concepts": []})["concepts"]
    if len(bank) < 6:
        raise SystemExit("content/bank.json needs at least 6 concepts")
    out = []
    for i in range(6):
        c = dict(bank[(cursor + i) % len(bank)])
        c["slot"] = i
        c["day"] = 1
        out.append(c)
    return validate_concepts(out), (cursor + 6) % len(bank)


def make_posts(concepts: list[dict], date_str: str, image_path_for) -> list[dict]:
    d = date.fromisoformat(date_str)
    posts = []
    for i, c in enumerate(concepts):
        slot = render.SLOTS[i]
        hh, mm = map(int, slot["time"].split(":"))
        local = datetime(d.year, d.month, d.day, hh, mm, tzinfo=TZ)
        pid = f"{date_str}-s{i + 1}"
        posts.append({
            "id": pid,
            "day": None,
            "slot": i,
            "date": date_str,
            "weekday": d.strftime("%A"),
            "time": slot["time"],
            "iso": local.isoformat(),
            "utc": local.astimezone(ZoneInfo("UTC")).isoformat().replace("+00:00", "Z"),
            "label": slot["label"],
            "slotName": slot["name"],
            "quote": c["quote"],
            "highlight": c.get("highlight", ""),
            "source": c.get("source", ""),
            "caption": c["caption"],
            "alt": c["alt"],
            "image": image_path_for(i),
            "style": c["style"],
            "scene": c["scene"],
            "status": "ready",
        })
    return posts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", default=datetime.now(TZ).date().isoformat(), help="date to generate (default: today in Asia/Kolkata)")
    ap.add_argument("--use-bank", action="store_true", help="kept for compatibility; the curated bank is always the source")
    ap.add_argument("--out-dir", default=str(ROOT / "public" / "posts"))
    ap.add_argument("--plan-dir", default="")
    ap.add_argument("--no-state", action="store_true", help="do not update content/state.json or public/data/live.json")
    args = ap.parse_args()

    date_str = date.fromisoformat(args.date).isoformat()
    plan_dir = Path(args.plan_dir) if args.plan_dir else ROOT / "out" / "live" / date_str
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plan_dir.mkdir(parents=True, exist_ok=True)
    LIVE_CONTENT_DIR.mkdir(parents=True, exist_ok=True)

    saved = LIVE_CONTENT_DIR / f"{date_str}.json"
    state = load_json(STATE_PATH, {"cursor": 0, "lastGenerated": None})
    source = "saved"

    if saved.exists():
        day = load_json(saved, {})
        concepts = validate_concepts(day["concepts"])
        posts = day["posts"]
        # make sure images exist locally
        for i, p in enumerate(posts):
            target = out_dir / f"{date_str}-s{i + 1}.jpg"
            if not target.exists():
                render.render_post(concepts[i], target)
        for i, p in enumerate(posts):
            p["image"] = f"/posts/{date_str}-s{i + 1}.jpg"
    else:
        concepts, new_cursor = bank_concepts(int(state.get("cursor", 0)))
        source = "bank"
        if not args.no_state:
            state["cursor"] = new_cursor
        posts = make_posts(concepts, date_str, lambda i: f"/posts/{date_str}-s{i + 1}.jpg")
        for i, c in enumerate(concepts):
            target = out_dir / f"{date_str}-s{i + 1}.jpg"
            render.render_post(c, target)

    plan = {
        "date": date_str,
        "timezone": TZ_NAME,
        "source": source,
        "posts": posts,
    }
    save_json(plan_dir / "plan.json", plan)
    save_json(plan_dir / "captions.json", {p["id"]: {"quote": p["quote"], "source": p.get("source", ""), "caption": p["caption"], "alt": p["alt"]} for p in posts})
    if not args.no_state:
        save_json(saved, {"date": date_str, "source": source, "concepts": concepts, "posts": posts})
        state["lastGenerated"] = date_str
        save_json(STATE_PATH, state)
        live = load_json(LIVE_JSON, {"days": {}})
        days = live.get("days", {})
        days[date_str] = posts
        # keep 21 days of generated days for late posts and dashboard history
        cutoff = (date.fromisoformat(date_str) - timedelta(days=21)).isoformat()
        days = {k: v for k, v in sorted(days.items()) if k >= cutoff}
        save_json(LIVE_JSON, {"days": days})

    print(f"Generated {len(posts)} posts for {date_str} from {source}")
    print(f"Plan: {plan_dir / 'plan.json'}")
    print(f"Images: {out_dir}")


if __name__ == "__main__":
    main()
