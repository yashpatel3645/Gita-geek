"""Make one Gita Geek short: python make.py content/day01.json"""
import base64, io, json, math, os, subprocess, sys, time, urllib.error, urllib.request, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H, F, SR = 1080, 1920, 24, 48000
ep = json.load(open(sys.argv[1], encoding="utf-8"))
os.makedirs("out", exist_ok=True)


def speak(text, style):
    body = {"model": "gemini-3.8-flash-tts",
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                       "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": ep["voice"]}]}}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions", json.dumps(body).encode(),
        {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            data = json.load(urllib.request.urlopen(req, timeout=180))
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            print(f"Voice request failed ({e.code}): {msg}", flush=True)
            if "per day" in msg:
                raise SystemExit("Today's free voice limit is used up. Run again tomorrow.")
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise SystemExit("Could not create the voice. See the message above.")
            time.sleep(30 * (attempt + 1))
    audio = [c for s in data["steps"] if s["type"] == "model_output"
             for c in s["content"] if c["type"] == "audio"][-1]["data"]
    with wave.open(io.BytesIO(base64.b64decode(audio))) as w:
        rate = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    a = np.interp(np.arange(0, len(a), rate / SR), np.arange(len(a)), a)
    return trim(a)


def trim(a):
    """Cut the silence at both ends."""
    loud = np.flatnonzero(np.abs(a) > 0.015)
    return a[max(0, loud[0] - SR // 50): loud[-1] + SR // 10]


def split(a, texts):
    """Cut one recording back into its lines, at the pauses that best fit each line's length."""
    if len(texts) == 1:
        return [a]
    n = SR // 100
    quiet = [np.abs(a[i:i + n]).max() <= 0.015 for i in range(0, len(a), n)]
    gaps, start = [], None  # (middle sample, length in seconds)
    for i, q in enumerate(quiet + [False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if i - start >= 15:
                gaps.append(((start + i) // 2 * n, (i - start) / 100))
            start = None
    size = np.array([len(t) for t in texts], float)
    want = np.cumsum(size / size.sum() * len(a))[:-1]
    # choose one pause per line break, in order: long pauses near the expected place score best
    best = {-1: (0.0, [])}
    for target in want:
        nxt = {}
        for g, (pos, secs) in enumerate(gaps):
            prior = [v for k, v in best.items() if k < g]
            if prior:
                score, path = max(prior, key=lambda v: v[0])
                nxt[g] = (score + 2 * min(secs, 1.5) - abs(pos - target) / SR, path + [pos])
        best = nxt
        if not best:
            raise SystemExit("Could not find the pauses between lines in the voice recording.")
    edges = [0] + max(best.values(), key=lambda v: v[0])[1] + [len(a)]
    pieces = [trim(a[i:j]) for i, j in zip(edges, edges[1:])]
    for text, piece in zip(texts, pieces):
        if not .03 < len(piece) / SR / len(text) < .25:  # seconds per character
            raise SystemExit(f"The voice recording did not split cleanly at: {text}")
    return pieces


def narrate(lines):
    """One voice request for the Hindi lines and one for the shloka, to fit the free daily limit."""
    styles = {False: "gripping, warm, confident Hindi storyteller, brisk and energetic",
              True: "reverent, powerful Sanskrit recitation, clear pronunciation, steady pace"}
    spoken = [None] * len(lines)
    asked = False
    for shloka, style in styles.items():
        which = [i for i, l in enumerate(lines) if l["shloka"] == shloka]
        if not which:
            continue
        if asked:
            time.sleep(21)  # free tier allows 3 voice requests a minute
        asked = True
        texts = [lines[i]["say"] for i in which]
        audio = speak("\n\n".join(texts), style + ". Pause for one full second between paragraphs")
        for i, piece in zip(which, split(audio, texts)):
            spoken[i] = piece
    return spoken


def quicken(a, speed):
    """Cut long pauses to 0.16s, then speed up without changing the pitch."""
    n = SR // 50
    keep, quiet = [], 0
    for i in range(0, len(a), n):
        quiet = 0 if np.abs(a[i:i + n]).max() > 0.015 else quiet + 1
        if quiet <= 8:
            keep.append(a[i:i + n])
    raw = np.concatenate(keep).astype(np.float32).tobytes()
    fmt = ["-f", "f32le", "-ar", str(SR), "-ac", "1"]
    out = subprocess.run(["ffmpeg", "-loglevel", "error", *fmt, "-i", "-", "-af", f"atempo={speed}", *fmt, "-"],
                         input=raw, capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32)


def reuse(video):
    """Keep the sound of an already approved video and read its line timings from its cuts (no voice requests)."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "out/audio.wav"], check=True)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", "scale=54:96", "-pix_fmt", "gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    light = np.frombuffer(raw, np.uint8).reshape(-1, 96 * 54).mean(1)
    cuts = [n / F for n in range(3, len(light)) if light[n] - light[n - 1] > 5]
    # The old style flashed at the start and middle of every line, so each line ends at 2 * middle - start.
    # A flash can be hidden by a change to a darker picture; the middle cuts give its place.
    starts, k = [0.0], 0
    for _ in ep["lines"]:
        if k >= len(cuts):
            raise SystemExit(f"Could not read the timings from {len(cuts)} cuts")
        end = 2 * cuts[k] - starts[-1]
        k += 1
        if k < len(cuts) and abs(cuts[k] - end) < .15:
            end, k = cuts[k], k + 1
        starts.append(end)
    end = starts.pop()
    if k != len(cuts) or abs(end + .5 - len(light) / F) > .4:
        raise SystemExit(f"Timings do not add up: ends at {end:.2f}, video is {len(light) / F:.2f}")
    print("line starts", [round(x, 2) for x in starts], "end", round(end, 2))
    return list(zip(starts, starts[1:] + [end])), len(light) / F


def soundtrack():
    """Voice plus original background sound, written to out/audio.wav."""
    parts, spans, t = [], [], 0.0
    for line, raw in zip(ep["lines"], narrate(ep["lines"])):
        spoken = quicken(raw, 1.08 if line["shloka"] else 1.1)
        a = np.concatenate([spoken, np.zeros(int(SR * .18))])
        spans.append((t, t + len(a) / SR))
        parts.append(a)
        t += len(a) / SR
    voice = np.concatenate(parts + [np.zeros(SR // 2)])
    voice = voice / np.abs(voice).max() * .85
    T = len(voice) / SR

    # original background tone, booms and whooshes (no copyrighted music)
    x = np.arange(len(voice)) / SR
    bed = sum(np.sin(2 * np.pi * f * x) * g for f, g in [(130.8, 1), (196, .6), (261.6, .4)]) * .014
    rng = np.random.default_rng(1)


    def add(at, sig):
        i = int(at * SR)
        j = min(len(bed), i + len(sig))
        bed[i:j] += sig[:j - i]


    k = np.arange(SR // 2) / SR
    boom = np.sin(2 * np.pi * (45 * k + 6 * (1 - np.exp(-k * 18)))) * np.exp(-k * 7)
    add(0, boom * .55)
    ramp = np.arange(SR // 4) / (SR // 4)
    for a, _ in spans[1:]:
        add(max(0, a - .2), rng.standard_normal(len(ramp)) * ramp ** 3 * .07)
        add(a, boom * .22)
    with wave.open("out/audio.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(voice + bed, -1, 1) * 32767).astype(np.int16).tobytes())
    return spans, T


spans, T = reuse(os.environ["REUSE"]) if os.environ.get("REUSE") else soundtrack()


def font(size):
    return ImageFont.truetype("fonts/TiroDevanagariHindi-Regular.ttf", size, layout_engine=ImageFont.Layout.RAQM)


def card(text, size, gold):
    f = font(size)
    rows = []
    for part in text.split("\n"):
        row = ""
        for word in part.split():
            trial = (row + " " + word).strip()
            if row and f.getlength(trial) > 960:
                rows.append(row)
                row = word
            else:
                row = trial
        rows.append(row)
    lh = int(size * 1.55)
    im = Image.new("RGBA", (W, lh * len(rows) + 60))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 0, W - 30, im.height), 32, fill=(8, 5, 10, 150))
    for i, row in enumerate(rows):
        d.text((W / 2, 30 + lh * i + lh / 2), row, font=f, anchor="mm",
               fill=(255, 212, 120) if gold else (255, 250, 240), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def card_lit(text, size, lit):
    """Like card(), with word number `lit` glowing gold."""
    f = font(size)
    rows = []
    for part in text.split("\n"):
        row = []
        for word in part.split():
            if row and f.getlength(" ".join(row + [word])) > 960:
                rows.append(row)
                row = []
            row.append(word)
        rows.append(row)
    lh = int(size * 1.55)
    im = Image.new("RGBA", (W, lh * len(rows) + 60))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 0, W - 30, im.height), 32, fill=(8, 5, 10, 150))
    n, space = 0, f.getlength(" ")
    for i, row in enumerate(rows):
        x = (W - sum(f.getlength(w) for w in row) - space * (len(row) - 1)) / 2
        for word in row:
            d.text((x, 30 + lh * i + lh / 2), word, font=f, anchor="lm",
                   fill=(255, 196, 40) if n == lit else (255, 250, 240), stroke_width=3 if n == lit else 2,
                   stroke_fill=(90, 35, 0) if n == lit else (0, 0, 0))
            x += f.getlength(word) + space
            n += 1
    return im


def lit_card(i, age):
    """The card for line i with the word being spoken lit (timed by word length)."""
    line = ep["lines"][i]
    if line["show"] != line["say"]:
        return cards[i]
    words = line["show"].split()
    ends = np.cumsum([len(w) + 2 for w in words], dtype=float)
    a, b = spans[i]
    k = min(int(np.searchsorted(ends / ends[-1] * (b - a - .18), age, side="right")), len(words) - 1)
    if (i, k) not in lit_cache:
        lit_cache[(i, k)] = card_lit(line["show"], 66, k)
    return lit_cache[(i, k)]


lit_cache = {}

# golden dust floating up over the pictures
_rng = np.random.default_rng(3)
MOTES = 130
mx, my = _rng.uniform(0, W, MOTES), _rng.uniform(0, H, MOTES)
mr, mv = _rng.uniform(1.5, 6.5, MOTES), _rng.uniform(25, 95, MOTES)
mp = _rng.uniform(0, 6.283, MOTES)


def golden(im, now):
    sharp = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(sharp)
    for x0, y0, r, v, ph in zip(mx, my, mr, mv, mp):
        x = x0 + 34 * math.sin(now * .8 + ph)
        y = (y0 - v * now) % H
        k = .65 + .35 * math.sin(now * 2.2 + ph)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(int(255 * k), int(200 * k), int(85 * k)))
    glow = sharp.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5)).resize((W, H), Image.BILINEAR)
    light = ImageChops.add(sharp, ImageChops.add(glow, ImageChops.add(glow, glow)))
    return ImageChops.add(im.convert("RGB"), light).convert("RGBA")


def big(text, size, colour):
    while font(size).getlength(text) > 1000:
        size -= 4
    im = Image.new("RGBA", (W, int(size * 1.6)))
    ImageDraw.Draw(im).text((W / 2, size * .8), text, font=font(size), anchor="mm",
                            fill=colour, stroke_width=9, stroke_fill=(25, 5, 0))
    return im


cards = [card(l["show"], 76 if l["shloka"] else 66, l["shloka"]) for l in ep["lines"]]
hook = [big(ep["hook"][0], 150, (255, 255, 255)), big(ep["hook"][1], 230, (255, 214, 40)),
        big(ep["hook"][2], 92, (255, 255, 255))]
brand = big("Gita Geek", 60, (255, 222, 150))
# "art" is one picture, or a list with one picture for each line
names = ep["art"] if isinstance(ep["art"], list) else [ep["art"]]
pictures = {name: Image.open(name).convert("RGB") for name in set(names)}
# zoom at start, zoom at end, centre x, centre y
views = [(1.0, 1.09, .5, .45), (1.14, 1.04, .5, .38), (1.02, 1.12, .5, .40), (1.16, 1.06, .5, .36)]
FADE = .6


def scene(i, now):
    """The picture for line i at this moment, slowly zooming."""
    a, b = spans[i]
    z0, z1, cx, cy = views[i % len(views)]
    p = min(max((now - a + FADE / 2) / (b - a + FADE), 0), 1)
    z = z0 + (z1 - z0) * p
    art = pictures[names[i % len(names)]]
    aw, ah = art.size
    cw = min(aw, ah * W / H)
    w, h = cw / z, cw * H / W / z
    left = min(max(aw * cx - w / 2, 0), aw - w)
    top = min(max(ah * cy - h / 2, 0), ah - h)
    return art.resize((W, H), Image.BICUBIC, box=(left, top, left + w, top + h)).convert("RGBA")


def paste(im, layer, y, age):
    """Fade the words in gently."""
    k = min(max(age / .35, 0), 1)
    if k < 1:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * k)))
    im.paste(layer, ((W - layer.width) // 2, y - layer.height // 2), layer)


cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
       "-r", str(F), "-i", "-", "-i", "out/audio.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
       "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:a", "aac",
       "-shortest", "-movflags", "+faststart", "out/video.mp4"]
subprocess.run([sys.executable, "thumb.py", sys.argv[1]], check=True)
thumb = Image.open("out/thumb.jpg").convert("RGBA")
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for n in range(int(T * F)):
    now = n / F
    i = next((k for k, (a, b) in enumerate(spans) if a <= now < b), len(spans) - 1)
    a, b = spans[i]
    im = scene(i, now)
    if i and now - a < FADE / 2:  # cross-fade with the picture before
        im = Image.blend(scene(i - 1, now), im, .5 + (now - a) / FADE)
    elif i < len(spans) - 1 and b - now < FADE / 2:
        im = Image.blend(im, scene(i + 1, now), .5 - (b - now) / FADE)
    im = golden(im, now)
    if i == 0:
        paste(im, hook[0], 1200, 1)
        paste(im, hook[1], 1425, 1)
        paste(im, hook[2], 1640, now - b / 2)
    else:
        paste(im, brand, 140, 1)
        paste(im, lit_card(i, now - a), 1400, now - a)
    if now < .8:  # open on the cover picture, then fade softly into the video
        im = Image.blend(thumb, im, max(now - .5, 0) / .3)
    ImageDraw.Draw(im).rectangle((0, H - 14, W * now / T, H), fill=(255, 200, 40))
    p.stdin.write(im.convert("RGB").tobytes())
p.stdin.close()
if p.wait():
    raise SystemExit("ffmpeg failed")
print(f"Done: out/video.mp4 ({T:.1f} seconds)")
