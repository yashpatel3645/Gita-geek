"""Post a Mind Muscle Meld video: python mmm/upload.py mmm/queue/003-en.json out/video.mp4
Separate from Gita Geek: reads only MMM_ account keys and checks the account names before posting."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

THUMB = "out/thumb.jpg"  # made by mmm/thumb.py
PAGE_NAME, IG_NAME, CHANNEL = "Mind Muscle Meld", "mind_muscle_meld", "mind muscle meld"
FB = "https://graph.facebook.com/v25.0"
RUPLOAD = "https://rupload.facebook.com"


def call(url, data=None, headers=None, method=None):
    """Make one request and return (parsed JSON or {}, response headers)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=600) as r:
            body = r.read()
            return (json.loads(body) if body else {}), r.headers
    except urllib.error.HTTPError as e:
        # never print the URL: it can contain a token
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:600]}") from None


def form(**fields):
    return urllib.parse.urlencode(fields).encode()


def env(name):
    return os.environ.get(name, "").strip()


def check_meta():
    """Stop if the Facebook and Instagram keys are not for Mind Muscle Meld."""
    page = call(f"{FB}/{env('MMM_FB_PAGE_ID')}?fields=name&access_token={env('MMM_FB_PAGE_TOKEN')}")[0].get("name")
    ig = call(f"{FB}/{env('MMM_IG_USER_ID')}?fields=username&access_token={env('MMM_IG_ACCESS_TOKEN')}")[0].get("username")
    if page != PAGE_NAME or ig != IG_NAME:
        raise SystemExit(f"STOPPED: wrong account (page {page!r}, Instagram {ig!r})")


def full_caption(ep, shorts="#Shorts"):
    return ep["description"] + "\n\n" + " ".join(ep["hashtags"]).replace("#Shorts", shorts)


def youtube(ep, video):
    token = call("https://oauth2.googleapis.com/token", form(
        client_id=env("YT_CLIENT_ID"), client_secret=env("YT_CLIENT_SECRET"),
        refresh_token=env("MMM_YT_REFRESH_TOKEN"), grant_type="refresh_token"))[0]["access_token"]
    note = ("General wellbeing information, not medical advice." if ep["lang"] == "en"
            else "सामान्य जानकारी के लिए, यह चिकित्सीय सलाह नहीं है।")
    meta = {"snippet": {"title": ep["title"], "description": full_caption(ep) + "\n\n" + note, "categoryId": "27",
                        "tags": ep["tags"], "defaultLanguage": ep["lang"], "defaultAudioLanguage": ep["lang"]},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY") or "public", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    _, head = call("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                   json.dumps(meta).encode(),
                   {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                    "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
    result, _ = call(head["Location"], video, {"Content-Type": "video/mp4"}, "PUT")
    info = result.get("snippet", {})
    if CHANNEL not in (info.get("channelTitle") or "").lower().replace("-", " "):
        raise RuntimeError(f"WRONG CHANNEL: https://youtube.com/shorts/{result['id']} went to {info.get('channelTitle')!r}")
    set_thumbnail(result["id"], token)
    return (f"https://youtube.com/shorts/{result['id']} | channel: {info.get('channelTitle')} "
            f"({info.get('channelId')}) | {result.get('status', {}).get('privacyStatus')}")


def set_thumbnail(video_id, token):
    """Best effort: a missing thumbnail must never count as a failed upload."""
    if not os.path.exists(THUMB):
        return
    image = open(THUMB, "rb").read()
    for attempt in range(6):
        time.sleep(30)  # YouTube accepts a Short's thumbnail only once it has processed the video
        try:
            call(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}&uploadType=media",
                 image, {"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
            print("youtube thumbnail: set", flush=True)
            return
        except Exception as e:
            problem = e
    print(f"youtube thumbnail NOT set: {problem}", flush=True)


def reel_caption(ep):
    return full_caption(ep, "#Reels")


def instagram(ep, video, story=False):
    user, token = env("MMM_IG_USER_ID"), env("MMM_IG_ACCESS_TOKEN")
    fields = {"media_type": "STORIES"} if story else {"media_type": "REELS", "caption": reel_caption(ep), "thumb_offset": "1000"}
    box = call(f"{FB}/{user}/media", form(**fields, upload_type="resumable",
                                          is_ai_generated="true", access_token=token))[0]["id"]
    call(f"{RUPLOAD}/ig-api-upload/v25.0/{box}", video,
         {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(video)),
          "Content-Type": "application/octet-stream"})
    for _ in range(40):
        state = call(f"{FB}/{box}?fields=status_code,status&access_token={token}")[0]
        if state.get("status_code") == "FINISHED":
            break
        if state.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram rejected the video: {state.get('status')}")
        time.sleep(15)
    else:
        raise RuntimeError("Instagram was still processing after 10 minutes")
    post = call(f"{FB}/{user}/media_publish", form(creation_id=box, access_token=token))[0]["id"]
    return f"Instagram {'story' if story else 'post'} {post}"


def facebook(ep, video):
    page, token = env("MMM_FB_PAGE_ID"), env("MMM_FB_PAGE_TOKEN")
    vid = call(f"{FB}/{page}/video_reels", form(upload_phase="start", access_token=token))[0]["video_id"]
    call(f"{RUPLOAD}/video-upload/v25.0/{vid}", video,
         {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(video)),
          "Content-Type": "application/octet-stream"})
    call(f"{FB}/{page}/video_reels", form(upload_phase="finish", video_id=vid, video_state="PUBLISHED",
                                          description=reel_caption(ep), access_token=token))
    return f"Facebook reel {vid} (processing)"


def instagram_story(ep, video):
    return instagram(ep, video, story=True)


def facebook_story(ep, video):
    page, token = env("MMM_FB_PAGE_ID"), env("MMM_FB_PAGE_TOKEN")
    start = call(f"{FB}/{page}/video_stories", form(upload_phase="start", access_token=token))[0]
    if not start["upload_url"].startswith(RUPLOAD + "/"):
        raise RuntimeError("unexpected upload address from Facebook")
    call(start["upload_url"], video,
         {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(video)),
          "Content-Type": "application/octet-stream"})
    done = call(f"{FB}/{page}/video_stories", form(upload_phase="finish", video_id=start["video_id"],
                                                   access_token=token))[0]
    return f"Facebook story {done.get('post_id')}"


POSTS = {"youtube": youtube, "instagram": instagram, "facebook": facebook,
         "instagram_story": instagram_story, "facebook_story": facebook_story}


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    video = open(sys.argv[2], "rb").read()
    check_meta()
    failed = []
    for name, post in POSTS.items():
        try:
            print(f"{name}: {post(ep, video)}", flush=True)
        except Exception as e:  # carry on with the other platforms
            print(f"{name} FAILED: {e}", flush=True)
            failed.append(name)
    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}. Do not repost platforms that already posted.")


if __name__ == "__main__":
    main()
