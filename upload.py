"""Post out/video.mp4 to the chosen platforms: python upload.py content/day01.json"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

VIDEO = "out/video.mp4"
THUMB = "out/thumb.jpg"  # made by thumb.py
STORY = "out/story.mp4"  # made by story.py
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


def youtube(ep, video):
    token = call("https://oauth2.googleapis.com/token", form(
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"))[0]["access_token"]
    title = ep["title"] + " | Bhagavad Gita"  # searchable English words
    title = title if len(title) <= 100 else ep["title"][:100]
    description = ep["caption"] + "\n\nShri Krishna's lessons from the Bhagavad Gita, in Hindi. Gita Gyan by Gita Geek."
    meta = {"snippet": {"title": title, "description": description, "categoryId": "27",
                        "tags": ep["tags"], "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY") or "public", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    _, head = call("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                   json.dumps(meta).encode(),
                   {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                    "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
    result, _ = call(head["Location"], video, {"Content-Type": "video/mp4"}, "PUT")
    info = result.get("snippet", {})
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
    return ep["caption"].replace("#Shorts", "#Reels")


def instagram(ep, video, story=False):
    user, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    fields = {"media_type": "STORIES"} if story else {"media_type": "REELS", "caption": reel_caption(ep), "thumb_offset": "0"}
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
    page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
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
    page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
    start = call(f"{FB}/{page}/video_stories", form(upload_phase="start", access_token=token))[0]
    if not start["upload_url"].startswith(RUPLOAD + "/"):
        raise RuntimeError("unexpected upload address from Facebook")
    call(start["upload_url"], video,
         {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(video)),
          "Content-Type": "application/octet-stream"})
    done = call(f"{FB}/{page}/video_stories", form(upload_phase="finish", video_id=start["video_id"],
                                                   access_token=token))[0]
    return f"Facebook story {done.get('post_id')}"


NEEDS = {"youtube": (youtube, ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]),
         "instagram": (instagram, ["IG_USER_ID", "IG_ACCESS_TOKEN"]),
         "facebook": (facebook, ["FB_PAGE_ID", "FB_PAGE_TOKEN"]),
         "instagram_story": (instagram_story, ["IG_USER_ID", "IG_ACCESS_TOKEN"]),
         "facebook_story": (facebook_story, ["FB_PAGE_ID", "FB_PAGE_TOKEN"])}


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    video = open(VIDEO, "rb").read()
    wanted = [n for n in NEEDS if os.environ.get(f"POST_{n.upper()}") == "true"]
    if not wanted:
        raise SystemExit("No platform ticked.")
    failed = []
    for name in wanted:
        post, keys = NEEDS[name]
        missing = [k for k in keys if not os.environ.get(k)]
        try:
            if missing:
                raise RuntimeError(f"add these repository secrets first: {', '.join(missing)}")
            media = open(STORY, "rb").read() if name.endswith("_story") else video
            print(f"{name}: {post(ep, media)}", flush=True)
        except Exception as e:  # carry on with the other platforms
            print(f"{name} FAILED: {e}", flush=True)
            failed.append(name)
    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}. Do not re-tick platforms that already posted.")


if __name__ == "__main__":
    main()
