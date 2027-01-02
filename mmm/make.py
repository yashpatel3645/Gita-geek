"""Mind Muscle Meld code-animation short: python mmm/make.py mmm/content/sample-en.json  (separate from Gita Geek)."""
import base64, io, json, math, os, subprocess, sys, time, urllib.error, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, F, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
ep = json.load(open(sys.argv[1], encoding="utf-8"))
NAME = os.path.splitext(os.path.basename(sys.argv[1]))[0]
OUT = "out"
os.makedirs(OUT, exist_ok=True)


def trim(a):
    loud = np.flatnonzero(np.abs(a) > 0.015)
    return a[max(0, loud[0] - SR // 50): loud[-1] + SR // 20]


def speak(text, style):
    if os.environ.get("FAKE_VOICE"):  # local layout test only
        parts = []
        for t in text.split("\n\n"):
            n = int(SR * len(t) * .065)
            parts += [.3 * np.sin(2 * np.pi * 220 * np.arange(n) / SR), np.zeros(SR)]
        return trim(np.concatenate(parts))
    body = {"model": "gemini-3.8-flash-tts",
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                       "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": ep["voice"]}]}}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions", json.dumps(body).encode(),
        {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            data = json.load(urllib.request.urlopen(req, timeout=180))
            break
        except urllib.error.HTTPError as e:
            print(f"Voice request failed ({e.code}): {e.read().decode(errors='replace')[:400]}", flush=True)
            if e.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise SystemExit("Could not create the voice.")
            time.sleep(30 * (attempt + 1))
    audio = [c for s in data["steps"] if s["type"] == "model_output"
             for c in s["content"] if c["type"] == "audio"][-1]["data"]
    with wave.open(io.BytesIO(base64.b64decode(audio))) as w:
        rate = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    return trim(np.interp(np.arange(0, len(a), rate / SR), np.arange(len(a)), a))


def split(a, texts):
    """Cut one recording back into its lines, at the pauses that best fit each line's length."""
    n = SR // 100
    gaps, start = [], None
    for i, q in enumerate([np.abs(a[i:i + n]).max() <= 0.015 for i in range(0, len(a), n)] + [False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if i - start >= 15:
                gaps.append(((start + i) // 2 * n, (i - start) / 100))
            start = None
    size = np.array([len(t) for t in texts], float)
    best = {-1: (0.0, [])}
    for target in np.cumsum(size / size.sum() * len(a))[:-1]:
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
        if not .03 < len(piece) / SR / len(text) < .25:
            raise SystemExit(f"The voice recording did not split cleanly at: {text}")
    return pieces


def quicken(a, speed):
    n = SR // 50
    keep, quiet = [], 0
    for i in range(0, len(a), n):
        quiet = 0 if np.abs(a[i:i + n]).max() > 0.015 else quiet + 1
        if quiet <= 8:
            keep.append(a[i:i + n])
    fmt = ["-f", "f32le", "-ar", str(SR), "-ac", "1"]
    out = subprocess.run(["ffmpeg", "-loglevel", "error", *fmt, "-i", "-", "-af", f"atempo={speed}", *fmt, "-"],
                         input=np.concatenate(keep).astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32)


# ---- sound: no long silence at either end, and a hum that joins up on replay
lines = ep["lines"]
texts = [l["say"] for l in lines]
style = ("curious, intimate, confident narrator of a mind-psychology short, natural and brisk"
         + (", natural conversational Hindi" if ep["lang"] == "hi" else "") + ". Pause for one full second between paragraphs")
parts, spans, t = [], [], 0.0
for i, piece in enumerate(split(speak("\n\n".join(texts), style), texts)):
    gap = .05 if i == len(lines) - 1 else .22
    a = np.concatenate([quicken(piece, 1.05), np.zeros(int(SR * gap))])
    spans.append((t, t + len(a) / SR))
    parts.append(a)
    t += len(a) / SR
N = int(t * F)
T = N / F
voice = np.concatenate(parts)[:int(T * SR)]
x = np.arange(len(voice)) / SR
hum = sum(np.sin(2 * np.pi * (round(f * T) / T) * x) * g for f, g in [(110, 1), (165, .6), (220, .35)])
hum *= .014 * (1 + .35 * np.sin(2 * np.pi * round(T / 4) * x / T))
sound = voice / np.abs(voice).max() * .85 + hum
for a0, _ in spans[1:]:  # soft chime when the picture changes
    i = int(a0 * SR)
    k = np.arange(min(SR // 2, len(sound) - i)) / SR
    sound[i:i + len(k)] += .04 * np.sin(2 * np.pi * 880 * k) * np.exp(-k * 9) * np.minimum(k * 200, 1)
with wave.open(f"{OUT}/audio.wav", "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(sound, -1, 1) * 32767).astype(np.int16).tobytes())

# ---- shapes: thousands of dots that flow from one drawing into the next
DOTS, CY = 2600, 730
rng = np.random.default_rng(7)


def shape(kind):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    c, y = W // 2, CY

    def ring(x0, y0, r, wide, a=0, b=360):
        d.arc((x0 - r, y0 - r, x0 + r, y0 + r), a, b, fill=255, width=wide)

    def dot(x0, y0, r, fill=255):
        d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=fill)

    if kind == "moon":
        dot(c - 30, y, 290)
        dot(c + 110, y - 80, 260, 0)
        for sx, sy, r in [(850, 430, 22), (780, 620, 14), (200, 470, 17), (880, 880, 18)]:
            dot(sx, sy, r)
    elif kind == "loop":
        ring(c, y, 300, 62, -50, 260)
        d.polygon([(c - 150, y - 345), (c + 30, y - 300), (c - 95, y - 175)], fill=255)
    elif kind == "warning":
        d.line([(c, y - 330), (c + 360, y + 270), (c - 360, y + 270), (c, y - 330), (c + 30, y - 280)],
               fill=255, width=52, joint="curve")
        d.rounded_rectangle((c - 34, y - 110, c + 34, y + 100), 30, fill=255)
        dot(c, y + 180, 40)
    elif kind == "burst":
        for k in range(16):
            a = k * math.tau / 16
            r0, r1 = 130, 400 if k % 2 == 0 else 300
            d.line((c + r0 * math.cos(a), y + r0 * math.sin(a), c + r1 * math.cos(a), y + r1 * math.sin(a)),
                   fill=255, width=34)
        dot(c, y, 70)
    elif kind == "brain":  # side view: bumpy outline, folds and stem
        pts = []
        for k in range(361):
            a = math.radians(k)
            bump = 1 + .055 * abs(math.sin(a * 6))
            low = .74 if math.sin(a) > 0 else 1
            pts.append((c + 365 * bump * math.cos(a), y + 290 * bump * math.sin(a) * low))
        d.line(pts, fill=255, width=28, joint="curve")
        for fx, fy, wide, amp in [(-250, -90, 330, 38), (20, -160, 250, 34), (-280, 50, 260, 32), (-20, -20, 300, 42),
                                  (40, 110, 230, 30)]:
            d.line([(c + fx + u, y + fy + amp * math.sin(u / wide * math.tau * 1.35)) for u in range(0, wide, 8)],
                   fill=255, width=22, joint="curve")
        d.line((c + 40, y + 215, c + 100, y + 300, c + 105, y + 385), fill=255, width=62, joint="curve")
    elif kind == "breathe":
        for r, wide in [(360, 20), (265, 26), (165, 34)]:
            ring(c, y, r, wide)
        dot(c, y, 70)
    elif kind == "eye":
        d.arc((c - 390, y - 210, c + 390, y + 560), 222, 318, fill=255, width=40)
        d.arc((c - 390, y - 560, c + 390, y + 210), 42, 138, fill=255, width=40)
        ring(c, y, 125, 36)
        dot(c, y, 55)
    elif kind == "phone":
        d.rounded_rectangle((c - 210, y - 390, c + 210, y + 390), 70, outline=255, width=34)
        d.rounded_rectangle((c - 70, y - 345, c + 70, y - 312), 15, fill=255)
        for k in range(3):
            d.rounded_rectangle((c - 140, y - 220 + k * 170, c + 140, y - 100 + k * 170), 30, outline=255, width=20)
    elif kind == "bell":
        d.pieslice((c - 220, y - 300, c + 220, y + 160), 180, 360, fill=255)
        d.rectangle((c - 220, y - 72, c + 220, y + 180), fill=255)
        d.rounded_rectangle((c - 300, y + 175, c + 300, y + 245), 35, fill=255)
        dot(c, y + 310, 65)
        dot(c, y - 315, 38)
        dot(c + 235, y - 260, 75)
    elif kind == "question":
        ring(c, y - 150, 190, 85, 180, 400)
        d.line((c + 150, y - 30, c, y + 80, c, y + 150), fill=255, width=85, joint="curve")
        dot(c, y + 300, 60)
    elif kind == "heart":
        pts = [(c + 21 * 16 * math.sin(k / 50) ** 3, y - 21 * (13 * math.cos(k / 50) - 5 * math.cos(2 * k / 50)
               - 2 * math.cos(3 * k / 50) - math.cos(4 * k / 50))) for k in range(316)]
        d.line(pts, fill=255, width=52, joint="curve")
    elif kind == "clock":
        ring(c, y, 330, 48)
        d.line((c, y - 220, c, y, c + 150, y + 90), fill=255, width=44, joint="curve")
        for k in range(12):
            dot(c + 260 * math.cos(k * math.tau / 12), y + 260 * math.sin(k * math.tau / 12), 14)
    elif kind == "bulb":
        ring(c, y - 100, 235, 40)
        for k, half in enumerate([110, 95, 70]):
            d.rounded_rectangle((c - half, y + 165 + k * 60, c + half, y + 200 + k * 60), 17, fill=255)
        d.line((c - 70, y - 100, c - 25, y - 40, c + 25, y - 100, c + 70, y - 40), fill=255, width=22)
    elif kind == "wave":
        for k in range(3):
            d.line([(x, y - 170 + k * 170 + 55 * math.sin(x / 75 + k)) for x in range(150, 931, 10)],
                   fill=255, width=40, joint="curve")
    elif kind == "stairs":
        d.line((150, y + 300, 330, y + 300, 330, y + 130, 520, y + 130, 520, y - 40, 710, y - 40, 710, y - 210,
                920, y - 210), fill=255, width=55, joint="curve")
        dot(810, y - 310, 55)
    elif kind == "lock":
        d.rounded_rectangle((c - 240, y - 40, c + 240, y + 330), 60, outline=255, width=50)
        ring(c, y - 120, 165, 50, 180, 360)
        d.line((c - 140, y - 120, c - 140, y - 40), fill=255, width=50)
        d.line((c + 140, y - 120, c + 140, y - 40), fill=255, width=50)
        dot(c, y + 120, 50)
        d.line((c, y + 120, c, y + 220), fill=255, width=36)
    elif kind == "sun":
        dot(c, y, 170)
        for k in range(12):
            a = k * math.tau / 12
            d.line((c + 240 * math.cos(a), y + 240 * math.sin(a), c + 370 * math.cos(a), y + 370 * math.sin(a)),
                   fill=255, width=36)
    elif kind == "hourglass":
        d.line((c - 220, y - 340, c + 220, y - 340), fill=255, width=55)
        d.line((c - 220, y + 340, c + 220, y + 340), fill=255, width=55)
        d.line((c - 190, y - 320, c + 190, y + 320), fill=255, width=40)
        d.line((c + 190, y - 320, c - 190, y + 320), fill=255, width=40)
        d.polygon([(c - 120, y + 320), (c + 120, y + 320), (c, y + 130)], fill=255)
    ys, xs = np.nonzero(np.asarray(m) > 128)
    pick = rng.choice(len(xs), DOTS, replace=len(xs) < DOTS)
    p = np.stack([xs[pick], ys[pick]], 1).astype(float) + rng.uniform(-1.5, 1.5, (DOTS, 2))
    order = np.argsort(np.arctan2(p[:, 1] - CY, p[:, 0] - c) + rng.uniform(-.25, .25, DOTS))
    return p[order]


shapes = [shape(l["shape"]) for l in lines]
COL = {"moon": (120, 170, 255), "loop": (180, 120, 255), "warning": (255, 170, 60), "burst": (255, 85, 95),
       "brain": (80, 225, 210), "breathe": (110, 235, 160), "eye": (150, 160, 255), "phone": (80, 200, 255),
       "bell": (255, 190, 70), "question": (230, 110, 230), "heart": (255, 100, 140), "clock": (130, 190, 255),
       "bulb": (255, 215, 80), "wave": (90, 200, 250), "stairs": (140, 230, 120), "lock": (200, 150, 255),
       "sun": (255, 165, 70), "hourglass": (235, 190, 120)}
colours = [np.array(COL[l["shape"]], float) for l in lines]
phase = rng.uniform(0, math.tau, DOTS)
size = rng.uniform(.5, 1.0, DOTS)
delay = rng.uniform(0, .35, DOTS)
swirl = rng.uniform(-150, 150, DOTS)
sx, sy, sp = rng.uniform(0, W, 220), rng.uniform(0, H, 220), rng.uniform(0, math.tau, 220)
MORPH = .75


def ease(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def dots(now):
    i = max(k for k, (a, _) in enumerate(spans) if a <= now + 1e-9)
    start, end = spans[i]
    nxt = (i + 1) % len(lines)
    # the change happens at the end of each line, so the last drawing flows back into the first
    m = np.clip((now - (end - MORPH)) / MORPH, 0, 1)
    e = ease((m - delay) / (1 - delay))
    p = shapes[i] * (1 - e[:, None]) + shapes[nxt] * e[:, None]
    d = p - (W / 2, CY)
    turn = np.sin(math.pi * e) * swirl
    p = p + np.stack([-d[:, 1], d[:, 0]], 1) / (np.linalg.norm(d, axis=1)[:, None] + 1) * turn[:, None]
    kind = lines[i]["shape"]
    if kind == "breathe":
        p = (W / 2, CY) + (p - (W / 2, CY)) * (1 + .13 * math.sin(math.pi * 2 * (now - start) / (end - start)) * (1 - m))
    if kind == "burst":
        p = (W / 2, CY) + (p - (W / 2, CY)) * (1 + .12 * (now - start) / (end - start) * (1 - m))
    wob = 2 * math.pi * round(T / 3) * now / T
    p = p + 4.5 * np.stack([np.sin(wob + phase), np.cos(wob * 2 + phase)], 1)
    col = colours[i] * (1 - ease(m)) + colours[nxt] * ease(m)
    return p, col


yy, xx = np.mgrid[0:H // 4, 0:W // 4] * 4.0


def background(now, col):
    g = np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - CY) / 720) ** 2))
    base = np.array((7, 8, 20), float) + g[..., None] * col * .17
    return Image.fromarray(base.astype(np.uint8)).resize((W, H), Image.BILINEAR)


def picture(now):
    p, col = dots(now)
    layer = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(layer)
    for k in range(220):
        v = int(45 + 40 * math.sin(2 * math.pi * 3 * now / T + sp[k]))
        d.ellipse((sx[k] - 2, sy[k] - 2, sx[k] + 2, sy[k] + 2), fill=(v, v, v + 20))
    light = [tuple((col * s + 255 * max(s - .82, 0) * 2).clip(0, 255).astype(int)) for s in np.linspace(.5, 1, 12)]
    for (x0, y0), s in zip(p.tolist(), size.tolist()):
        r = 1.6 + 3.2 * s
        d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=light[min(int((s - .5) * 24), 11)])
    glow = layer.resize((W // 6, H // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    base = np.asarray(background(now, col), np.uint16)
    total = base + np.asarray(layer, np.uint16) + (np.asarray(glow, np.uint16) * 7 // 4)
    return Image.fromarray(np.minimum(total, 255).astype(np.uint8)), col


# ---- captions: a few words at a time, the spoken one lit
FONT = ImageFont.truetype(os.path.join(HERE, "fonts/Poppins-ExtraBold.ttf"), 78, layout_engine=ImageFont.Layout.RAQM)
chunks = []  # (start, end, words, word start times)
for (a0, a1), line in zip(spans, lines):
    words = line["say"].split()
    weight = np.array([len(w) + 2 for w in words], float)
    at = a0 + np.concatenate([[0], np.cumsum(weight)]) / weight.sum() * (a1 - a0 - .15)
    group, first = [], 0
    for n, word in enumerate(words):
        group.append(word)
        if len(group) == 4 or word[-1] in ".,:?।" and len(group) > 1 or n == len(words) - 1:
            chunks.append([float(at[first]), float(at[n + 1]), group, at[first:n + 1]])
            group, first = [], n + 1
for c, nxt in zip(chunks, chunks[1:]):
    c[1] = nxt[0]
chunks[-1][1] = T


def caption(im, now, col):
    c = next(c for c in reversed(chunks) if c[0] <= now + 1e-9)
    words, starts = c[2], c[3]
    lit = max(k for k, s in enumerate(starts) if s <= now + 1e-9) if now >= starts[0] else 0
    space = FONT.getlength(" ")
    rows, row = [], []
    for k, w in enumerate(words):
        if row and FONT.getlength(" ".join(words[j] for j in row + [k])) > 900:
            rows.append(row)
            row = []
        row.append(k)
    rows.append(row)
    d = ImageDraw.Draw(im)
    for r, row in enumerate(rows):
        x0 = (W - sum(FONT.getlength(words[k]) for k in row) - space * (len(row) - 1)) / 2
        y0 = 1350 + r * 130 - (len(rows) - 1) * 65
        for k in row:
            fill = tuple((col * .55 + 255 * .45).astype(int)) if k == lit else (255, 255, 255)
            d.text((x0, y0), words[k], font=FONT, anchor="lm", fill=fill, stroke_width=9, stroke_fill=(5, 5, 15))
            x0 += FONT.getlength(words[k]) + space
    return im


ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(F), "-i", "-", "-i", f"{OUT}/audio.wav", "-c:v", "libx264", "-preset", "medium",
                       "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                       f"{OUT}/{NAME}.mp4"], stdin=subprocess.PIPE)
for n in range(N):
    now = n / F
    im, col = picture(now)
    ff.stdin.write(caption(im, now, col).tobytes())
ff.stdin.close()
if ff.wait():
    raise SystemExit("Video encoding failed")
print(f"Done: {OUT}/{NAME}.mp4 ({T:.1f} seconds)")
