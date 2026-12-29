#!/usr/bin/env python3
"""Publish due Chaplincoded posts to Instagram with the official Instagram API.

The default is a safe dry run: it lists what would be published and touches nothing.
Add --live with IG_USER_ID, IG_ACCESS_TOKEN and PUBLIC_BASE_URL set to publish.

Environment:
    IG_USER_ID           Instagram professional account user ID
    IG_ACCESS_TOKEN      Instagram User access token (business login, 60 days)
    PUBLIC_BASE_URL      Public site origin that serves /posts/<id>.jpg
    IG_API_VERSION       default v27.0
    IG_API_HOST          default https://graph.instagram.com
    AI_LABEL             default false (photos are real public-domain film stills; set true for AI images)

Examples:
    .venv/bin/python scripts/publish.py --due
    .venv/bin/python scripts/publish.py --due --live
    .venv/bin/python scripts/publish.py --post-id 2026-12-26-s1 --live
    .venv/bin/python scripts/publish.py --plan out/live/2027-01-02/plan.json --due --live
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FEED_PATH = ROOT / "public" / "data" / "feed.json"
LIVE_JSON = ROOT / "public" / "data" / "live.json"
STATE_PATH = ROOT / "state" / "published.json"


class PublishError(RuntimeError):
    def __init__(self, message: str, code=None, subcode=None, status=None, raw=None):
        super().__init__(message)
        self.code = code
        self.subcode = subcode
        self.status = status
        self.raw = raw


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def normalise_feed_post(p: dict) -> dict:
    return {
        "id": p["id"],
        "utc": p["utc"],
        "iso": p.get("iso"),
        "time": p.get("time"),
        "caption": p["caption"],
        "alt": p["alt"],
        "image": p["image"],
        "source": p.get("source", "campaign"),
    }


def load_items(plan_path: str | None) -> list[dict]:
    feed = load_json(FEED_PATH, {"posts": []})
    feed_by_id = {p["id"]: normalise_feed_post(p) for p in feed.get("posts", [])}

    if plan_path:
        plan = load_json(Path(plan_path), {})
        tz = ZoneInfo(plan.get("timezone", "Asia/Kolkata"))
        items = []
        for p in plan.get("posts", []):
            if p.get("id") in feed_by_id and not p.get("utc"):
                items.append(feed_by_id[p["id"]])
                continue
            utc = p.get("utc")
            iso = p.get("iso")
            if not utc:
                if iso:
                    utc = parse_utc(iso).isoformat().replace("+00:00", "Z")
                else:
                    at = (p.get("targets") or [{}])[0].get("at")
                    if not at:
                        raise SystemExit(f"{p.get('id')} has no scheduled time")
                    local = datetime.fromisoformat(at).replace(tzinfo=tz)
                    utc = local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            image = p.get("image")
            if not image:
                media = p.get("media") or []
                image = media[0] if media else ""
                if image.startswith("../"):
                    image = "/" + image[3:]
            items.append({
                "id": p["id"],
                "utc": utc,
                "iso": iso or p.get("iso"),
                "time": p.get("time"),
                "caption": p["caption"],
                "alt": (p.get("alt") or [""])[0] if isinstance(p.get("alt"), list) else p.get("alt", ""),
                "image": image,
                "source": plan.get("source", "plan"),
            })
        return items

    items = list(feed_by_id.values())
    for day in (load_json(LIVE_JSON, {"days": {}}).get("days") or {}).values():
        for p in day:
            if p["id"] not in feed_by_id:
                items.append(normalise_feed_post({**p, "source": "live"}))
    items.sort(key=lambda x: parse_utc(x["utc"]))
    return items


class Instagram:
    def __init__(self, user_id: str, token: str, version: str, host: str, timeout: int = 60):
        self.user_id = user_id
        self.token = token
        self.version = version
        self.host = host.rstrip("/")
        self.timeout = timeout

    def _url(self, path: str) -> str:
        return f"{self.host}/{self.version}/{path.lstrip('/')}"

    def _request(self, method: str, path: str, data: dict | None = None) -> dict:
        def call(use_form_token: bool):
            params = dict(data or {})
            if use_form_token and method == "GET":
                params["access_token"] = self.token
            url = self._url(path)
            body = None
            headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
            if method == "GET":
                if params:
                    url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
            else:
                if use_form_token:
                    params["access_token"] = self.token
                body = urllib.parse.urlencode(params).encode("utf-8")
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as res:
                    return json.loads(res.read().decode("utf-8") or "{}")
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", "replace")
                try:
                    err = json.loads(raw).get("error", {})
                except Exception:
                    err = {}
                raise PublishError(
                    err.get("message") or raw[:300] or f"HTTP {e.code}",
                    code=err.get("code"), subcode=err.get("error_subcode"), status=e.code, raw=raw,
                ) from e
            except urllib.error.URLError as e:
                raise PublishError(f"Network error: {e.reason}") from e

        try:
            return call(False)
        except PublishError as e:
            # Some Graph setups expect the token in the form body instead of a bearer header.
            if e.code == 190 or (e.status in (400, 401) and "access token" in str(e).lower()):
                return call(True)
            raise

    def create_image_container(self, image_url: str, caption: str, alt_text: str, ai_label: bool) -> str:
        data = {"image_url": image_url, "caption": caption}
        if alt_text:
            data["alt_text"] = alt_text
        if ai_label:
            data["is_ai_generated"] = "true"
        res = self._request("POST", f"{self.user_id}/media", data)
        if "id" not in res:
            raise PublishError(f"Container creation returned no id: {res}", raw=json.dumps(res))
        return res["id"]

    def wait_until_ready(self, container_id: str, attempts: int = 15, delay: float = 2.0) -> str:
        last = "UNKNOWN"
        for _ in range(attempts):
            res = self._request("GET", f"{container_id}?fields=status_code,status")
            status = res.get("status_code") or res.get("status") or "UNKNOWN"
            last = status
            if status in ("FINISHED", "PUBLISHED"):
                return status
            if status in ("ERROR", "EXPIRED"):
                raise PublishError(f"Container {container_id} status is {status}: {res}", raw=json.dumps(res))
            time.sleep(delay)
        # Image containers are normally ready at once; let media_publish make the final call.
        print(f"  container still {last} after polling; trying media_publish", file=sys.stderr)
        return last

    def publish_container(self, container_id: str) -> str:
        res = self._request("POST", f"{self.user_id}/media_publish", {"creation_id": container_id})
        if "id" not in res:
            raise PublishError(f"Publish returned no id: {res}", raw=json.dumps(res))
        return res["id"]

    def permalink(self, media_id: str) -> str | None:
        try:
            res = self._request("GET", f"{media_id}?fields=permalink")
            return res.get("permalink")
        except Exception:
            return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plan", help="publish from one plan JSON instead of the site feed + live days")
    ap.add_argument("--due", action="store_true", help="only posts whose scheduled time has passed")
    ap.add_argument("--post-id", help="publish one post by id (regardless of schedule)")
    ap.add_argument("--live", action="store_true", help="really call Instagram; without this it is a dry run")
    ap.add_argument("--state", default=str(STATE_PATH), help="published-state JSON path")
    ap.add_argument("--max-late-minutes", type=int, default=int(os.environ.get("MAX_LATE_MINUTES", "90")),
                    help="skip posts more than this many minutes late; 0 disables the limit (default 90)")
    ap.add_argument("--ai-label", default=os.environ.get("AI_LABEL", "false").lower() not in ("0", "false", "no"))
    args = ap.parse_args()

    items = load_items(args.plan)
    if args.post_id:
        items = [x for x in items if x["id"] == args.post_id]
        if not items:
            raise SystemExit(f"Post not found: {args.post_id}")
    now = datetime.now(timezone.utc)
    if args.due:
        items = [x for x in items if parse_utc(x["utc"]) <= now]
    items.sort(key=lambda x: parse_utc(x["utc"]))

    state_path = Path(args.state)
    state = load_json(state_path, {"published": {}})
    published = state.setdefault("published", {})
    skipped = state.setdefault("skipped", {})

    max_late = args.max_late_minutes

    def late_minutes(item: dict) -> float:
        return (now - parse_utc(item["utc"])).total_seconds() / 60

    def is_stale(item: dict) -> bool:
        # A post requested by id is never skipped as late.
        return not args.post_id and max_late > 0 and late_minutes(item) > max_late

    due = [x for x in items if x["id"] not in published and x["id"] not in skipped]
    if not items:
        print("No posts to process.")
        return
    print(f"{len(items)} post(s) selected, {len(due)} unpublished. Time now: {now.isoformat(timespec='minutes')}")

    if not args.live:
        for x in items:
            when = parse_utc(x["utc"]).astimezone(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M IST")
            if x["id"] in published:
                print(f"[done]  {x['id']}  {when}  media {published[x['id']].get('mediaId')}")
            elif x["id"] in skipped:
                print(f"[skip]  {x['id']}  {when}  skipped earlier: {skipped[x['id']].get('reason', 'late')}")
            elif is_stale(x):
                print(f"[stale] {x['id']}  {when}  more than {max_late} min late; would be skipped")
            elif args.due and parse_utc(x["utc"]) > now:
                print(f"[later] {x['id']}  {when}")
            else:
                print(f"[ready] {x['id']}  {when}  {x['image']}")
        print("\nDry run. Add --live to publish. Required env: IG_USER_ID, IG_ACCESS_TOKEN, PUBLIC_BASE_URL.")
        if not due:
            print("Nothing is due and unpublished.")
        return

    missing = [k for k in ("IG_USER_ID", "IG_ACCESS_TOKEN", "PUBLIC_BASE_URL") if not os.environ.get(k, "").strip()]
    if missing:
        raise SystemExit("Missing env: " + ", ".join(missing))
    if not due:
        print("Nothing due and unpublished.")
        return

    base_url = os.environ["PUBLIC_BASE_URL"].strip().rstrip("/")
    if not base_url.startswith("https://"):
        raise SystemExit("PUBLIC_BASE_URL must start with https:// because Instagram fetches the image from it")
    ig = Instagram(
        user_id=os.environ["IG_USER_ID"].strip(),
        token=os.environ["IG_ACCESS_TOKEN"].strip(),
        version=os.environ.get("IG_API_VERSION", "v27.0").strip(),
        host=os.environ.get("IG_API_HOST", "https://graph.instagram.com").strip(),
    )

    failures = 0
    for x in due:
        if is_stale(x):
            skipped[x["id"]] = {
                "scheduledUtc": x["utc"],
                "skippedAt": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "reason": f"more than {max_late} minutes late",
            }
            save_json(state_path, state)
            print(f"Skipping {x['id']}: more than {max_late} minutes late. Publish it explicitly with --post-id if you still want it.")
            continue
        image_url = x["image"] if x["image"].startswith("http") else base_url + "/" + x["image"].lstrip("/")
        print(f"\nPublishing {x['id']} -> {image_url}")
        try:
            container = ig.create_image_container(image_url, x["caption"], x["alt"], args.ai_label)
            print(f"  container {container}")
            ig.wait_until_ready(container)
            media_id = ig.publish_container(container)
            permalink = ig.permalink(media_id)
            published[x["id"]] = {
                "mediaId": media_id,
                "containerId": container,
                "publishedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                "imageUrl": image_url,
                "permalink": permalink,
            }
            save_json(state_path, state)
            print(f"  published media {media_id}" + (f"  {permalink}" if permalink else ""))
        except PublishError as e:
            failures += 1
            print(f"  FAILED: {e}" + (f" (code {e.code}, subcode {e.subcode})" if e.code else ""), file=sys.stderr)
            if e.code == 190:
                print("  The access token is invalid or expired. Generate a new token in the Meta app dashboard.", file=sys.stderr)
            elif e.code == 10 or (e.code == 100 and e.subcode == 33):
                print("  Permission or object error. Check that the token has instagram_business_basic and instagram_business_content_publish.", file=sys.stderr)
            elif e.code == 9007 or "rate limit" in str(e).lower():
                print("  Instagram rate limit reached. Try again in the next run.", file=sys.stderr)
            # Stop on auth/token failures; continue for single-post errors.
            if e.code == 190:
                break
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
