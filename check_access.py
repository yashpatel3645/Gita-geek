"""Says what the saved keys may read. This log is public, so it prints permission names only: no keys, ids or numbers."""
import json, os, urllib.error, urllib.parse, urllib.request

E = os.environ
FB = "https://graph.facebook.com/v25.0"


def call(url, data=None, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, headers or {}), timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}


def why(body):
    error = body.get("error")
    if isinstance(error, dict):
        return {"code": error.get("code"), "status": error.get("status"),
                "reasons": [d.get("reason") for d in error.get("details", []) if d.get("reason")]}
    return error


form = urllib.parse.urlencode(dict(client_id=E["YT_CLIENT_ID"], client_secret=E["YT_CLIENT_SECRET"],
                                   refresh_token=E["YT_REFRESH_TOKEN"], grant_type="refresh_token")).encode()
status, body = call("https://oauth2.googleapis.com/token", form)
print("youtube sign-in", status, "scopes:", body.get("scope"), why(body) if status != 200 else "")
if status == 200:
    auth = {"Authorization": "Bearer " + body["access_token"]}
    for name, url in {
        "channel": "https://www.googleapis.com/youtube/v3/channels?part=statistics&mine=true",
        "analytics": "https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-12-01&endDate=2026-12-26&metrics=views",
    }.items():
        status, answer = call(url, headers=auth)
        print("youtube", name, status, "has data" if answer.get("items") or "rows" in answer else "", why(answer) or "")

for name in ("IG_ACCESS_TOKEN", "FB_PAGE_TOKEN"):
    token = E[name]
    q = urllib.parse.quote(token)
    status, body = call(f"{FB}/debug_token?input_token={q}&access_token={q}")
    data = body.get("data", {})
    print(name, status, "type:", data.get("type"), "scopes:", data.get("scopes"),
          "never expires" if data.get("expires_at") == 0 else "expires", why(body) or "")

user, q = E["IG_USER_ID"], urllib.parse.quote(E["IG_ACCESS_TOKEN"])
status, body = call(f"{FB}/{user}?fields=followers_count&access_token={q}")
print("instagram account", status, "followers" if "followers_count" in body else "", why(body) or "")
status, body = call(f"{FB}/{user}/media?fields=id,like_count&limit=1&access_token={q}")
print("instagram media", status, len(body.get("data", [])), why(body) or "")
if body.get("data"):
    status, body = call(f"{FB}/{body['data'][0]['id']}/insights?metric=views,reach,saved,shares&access_token={q}")
    print("instagram views", status, [m["name"] for m in body.get("data", [])], why(body) or "")
