"""Cover picture from the video plus big words: python mmm/thumb.py mmm/queue/003-en.json out/003-en.mp4"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ep = json.load(open(sys.argv[1], encoding="utf-8"))
os.makedirs("out", exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", sys.argv[2], "-frames:v", "1", "out/frame.png"], check=True)
im = Image.open("out/frame.png").convert("RGB")
shade = Image.new("L", (1, 1920))  # soft dark fade that hides the caption
shade.putdata([int(255 * min(max((y - 1100) / 150, 0), 1, max((1820 - y) / 150, 0))) for y in range(1920)])
im.paste(Image.new("RGB", im.size, (7, 8, 20)), (0, 0), shade.resize(im.size))
d = ImageDraw.Draw(im)
for text, y, size, colour in [(ep["thumb"][0], 1250, 125, (255, 255, 255)), (ep["thumb"][1], 1450, 170, (255, 214, 40))]:
    def font(s):
        return ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts/Poppins-ExtraBold.ttf"), s,
                                  layout_engine=ImageFont.Layout.RAQM)
    while font(size).getlength(text) > 980:
        size -= 4
    d.text((540, y), text, font=font(size), anchor="mm", fill=colour, stroke_width=8, stroke_fill=(5, 5, 15))
im.save("out/thumb.jpg", quality=90)
