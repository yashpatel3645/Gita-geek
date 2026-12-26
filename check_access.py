"""Says which Facebook fields the saved key may read. This log is public, so it prints names only: no keys, ids or numbers."""
import json, os, re, urllib.error, urllib.parse, urllib.request

FB = "https://graph.facebook.com/v26.0"
TOKEN, PAGE = os.environ["FB_PAGE_TOKEN"], os.environ["FB_PAGE_ID"]


def call(path, **query):
    url = f"{FB}/{path}?" + urllib.parse.urlencode({**query, "access_token": TOKEN})
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}


def why(body):
    e = body.get("error") or {}
    return (e.get("code"), re.sub(r"\d{5,}", "#", e.get("message", ""))[:300]) if e else ""


s, b = call("me", fields="id,name,followers_count,fan_count")
print("page:", s, sorted(b) if s == 200 else "", "same page" if b.get("id") == PAGE else "other id", why(b))
reel = None
for edge in ("video_reels", "videos", "published_posts"):
    for field in ("id", "description", "created_time", "permalink_url", "views", "likes.summary(true).limit(0)",
                  "comments.summary(true).limit(0)", "reactions.summary(true).limit(0)", "published", "status", "shares"):
        s, b = call(f"me/{edge}", fields=f"id,{field}", limit=2)
        rows = b.get("data", [])
        name = field.split(".")[0]
        print(edge, name, s, "rows", len(rows), "given" if any(name in r for r in rows) else "not given",
              "type " + type(rows[0].get(name)).__name__ if rows else "", why(b))
        if edge == "video_reels" and rows and not reel:
            reel = rows[0]["id"]
if reel:
    for path, q in ((f"{reel}/video_insights", {}), (f"{reel}/video_insights", {"metric": "fb_reels_total_plays"}),
                    (f"{reel}/video_insights", {"metric": "blue_reels_play_count"})):
        s, b = call(path, **q)
        print("reel insights", q, s, [m["name"] for m in b.get("data", [])], why(b))
s, b = call("me/insights", metric="page_media_view", period="day")
print("page insights", s, [m["name"] for m in b.get("data", [])], why(b))
