"""Make one Gita Geek short: python make.py content/day01.json"""
import base64, io, json, math, os, subprocess, sys, time, urllib.error, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
    loud = np.flatnonzero(np.abs(a) > 0.015)  # trim silence at both ends
    return a[max(0, loud[0] - SR // 50): loud[-1] + SR // 10]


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


parts, spans, t = [], [], 0.0
for number, line in enumerate(ep["lines"]):
    if number:
        time.sleep(21)  # free tier allows 3 voice requests a minute
    spoken = quicken(speak(line["say"], line["style"]), 1.08 if line["shloka"] else 1.22)
    a = np.concatenate([spoken, np.zeros(int(SR * .1))])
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
art = Image.open(ep["art"]).convert("RGB")
aw, ah = art.size
cw = min(aw, ah * W / H)
ch = cw * H / W
# zoom, centre x, centre y
views = [(1.0, .5, .45), (1.55, .34, .30), (1.6, .66, .40), (1.2, .48, .40), (2.1, .38, .27), (1.45, .55, .38)]
shots = []
for i, (a, b) in enumerate(spans):
    mid = (a + b) / 2
    if i == 0:
        shots += [(a, mid, (2.3, .38, .27)), (mid, b, (1.9, .64, .36))]
    else:
        shots += [(a, mid, views[2 * i % 6]), (mid, b, views[(2 * i + 3) % 6])]


def paste(im, layer, y, age):
    s = 1 + .35 * max(0, 1 - age / .18)  # pop in
    if s > 1:
        layer = layer.resize((int(W * s), int(layer.height * s)), Image.BILINEAR)
    im.paste(layer, ((W - layer.width) // 2, y - layer.height // 2), layer)


cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
       "-r", str(F), "-i", "-", "-i", "out/audio.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
       "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:a", "aac",
       "-shortest", "-movflags", "+faststart", "out/video.mp4"]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for n in range(int(T * F)):
    now = n / F
    i = next((k for k, (a, b) in enumerate(spans) if a <= now < b), len(spans) - 1)
    a, b, (z0, cx, cy) = next((s for s in shots if s[0] <= now < s[1]), shots[-1])
    age = now - a
    z = z0 * (1 + .09 * age / max(.1, b - a) + .12 * max(0, 1 - age / .2))
    w, h = cw / z, ch / z
    left = min(max(aw * cx - w / 2, 0), aw - w)
    top = min(max(ah * cy - h / 2, 0), ah - h)
    if now < .45:  # opening shake
        left = min(max(left + 14 * math.sin(now * 70) * (1 - now / .45), 0), aw - w)
    im = art.resize((W, H), Image.BILINEAR, box=(left, top, left + w, top + h)).convert("RGBA")
    if i == 0:
        paste(im, hook[0], 1200, 1)
        paste(im, hook[1], 1425, now)
        if now > spans[0][1] / 2:
            paste(im, hook[2], 1640, now - spans[0][1] / 2)
    else:
        paste(im, brand, 140, 1)
        paste(im, cards[i], 1400, now - spans[i][0])
    flash = max(0, 1 - age / .12) if now > .1 else 0
    if flash:
        im = Image.blend(im, Image.new("RGBA", (W, H), (255, 230, 180, 255)), .45 * flash)
    ImageDraw.Draw(im).rectangle((0, H - 14, W * now / T, H), fill=(255, 200, 40))
    p.stdin.write(im.convert("RGB").tobytes())
p.stdin.close()
if p.wait():
    raise SystemExit("ffmpeg failed")
print(f"Done: out/video.mp4 ({T:.1f} seconds)")
