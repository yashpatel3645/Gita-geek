"""Check the Mind Muscle Meld YouTube key without posting. Prints no keys."""
import json, os, sys, urllib.error, urllib.parse, urllib.request

token = os.environ.get("MMM_YT_REFRESH_TOKEN", "")
if not token:
    sys.exit("RESULT: secret MMM_YT_REFRESH_TOKEN is missing or empty")
print("RESULT: secret found")
print("RESULT: same as Gita Geek token:", token.strip() == os.environ.get("YT_REFRESH_TOKEN", "").strip())
print("RESULT: extra spaces or new lines:", token != token.strip())
body = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                               "refresh_token": token.strip(), "grant_type": "refresh_token"}).encode()
try:
    d = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", body, timeout=60))
except urllib.error.HTTPError as e:
    err = json.load(e)
    sys.exit(f"RESULT: refused {e.code} {err.get('error')} {err.get('error_description')}")
print("RESULT: works")
print("RESULT: permissions:", d.get("scope"))


def get(path, token, **params):
    url = f"https://graph.facebook.com/v25.0/{path}?" + urllib.parse.urlencode({**params, "access_token": token})
    try:
        return json.load(urllib.request.urlopen(url, timeout=60)), None
    except urllib.error.HTTPError as e:
        err = json.load(e).get("error", {})
        return None, f"{e.code} code {err.get('code')}: {err.get('message')}"


v = {n: os.environ.get(n, "") for n in ["MMM_FB_PAGE_ID", "MMM_FB_PAGE_TOKEN", "MMM_IG_USER_ID", "MMM_IG_ACCESS_TOKEN"]}
for n, x in v.items():
    old = os.environ.get(n[4:], "")
    print(f"RESULT: {n} present={bool(x)} spaces={x != x.strip()} same_as_gita={bool(x) and x.strip() == old.strip()} digits_only={x.strip().isdigit()}")
page, ptok, ig, itok = (x.strip() for x in v.values())
for label, tok in [("page token", ptok), ("instagram token", itok)]:
    d, err = get("me", tok, fields="id,name")
    print(f"RESULT: {label} belongs to:", err or d.get("name"), "| matches page id:", bool(d) and d.get("id") == page)
    d, err = get("debug_token", tok, input_token=tok)
    d = (d or {}).get("data", {})
    print(f"RESULT: {label} check:", err or f"type={d.get('type')} valid={d.get('is_valid')} expires_at={d.get('expires_at')} permissions={d.get('scopes')}")
d, err = get(page, ptok, fields="name,instagram_business_account")
print("RESULT: page:", err or d.get("name"), "| linked Instagram matches:", bool(d) and d.get("instagram_business_account", {}).get("id") == ig)
d, err = get(ig, itok, fields="username")
print("RESULT: instagram account:", err or d.get("username"))
