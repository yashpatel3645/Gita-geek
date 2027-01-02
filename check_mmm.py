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
