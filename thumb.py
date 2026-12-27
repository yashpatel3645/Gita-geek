"""Make out/thumb.jpg, the cover picture: python3 thumb.py content/day13.json"""
import json, os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

W, H = 1080, 1920
ep = json.load(open(sys.argv[1], encoding="utf-8"))
art = ep["art"][0] if isinstance(ep["art"], list) else ep["art"]
im = Image.open(art).convert("RGB")
scale = max(W / im.width, H / im.height)
im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
im = im.crop(((im.width - W) // 2, 0, (im.width - W) // 2 + W, H))
im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.12)).enhance(1.25).convert("RGBA")

# darken behind the words so they read on a small screen
shade = Image.new("L", (1, H))
shade.putdata([int(225 * min(max((y - 760) / 320, 0), 1)) for y in range(H)])
dark = Image.new("RGBA", (W, H), (15, 3, 0, 0))
dark.putalpha(shade.resize((W, H)))
im = Image.alpha_composite(im, dark)
d = ImageDraw.Draw(im)


def write(text, y, size, colour, box=None):
    def font(s):
        return ImageFont.truetype("fonts/TiroDevanagariHindi-Regular.ttf", s, layout_engine=ImageFont.Layout.RAQM)
    while font(size).getlength(text) > 960:
        size -= 4
    if box:
        half = font(size).getlength(text) / 2 + 40
        d.rounded_rectangle((W / 2 - half, y - size * .85, W / 2 + half, y + size * .85), 30, fill=box)
    d.text((W / 2, y), text, font=font(size), anchor="mm", fill=colour, stroke_width=0 if box else 10,
           stroke_fill=(25, 5, 0))


# kept in the middle so the profile grid does not cut the words off
write(ep["hook"][0], 1090, 165, (255, 255, 255))
write(ep["hook"][1], 1310, 215, (255, 214, 40))
write(ep["hook"][2], 1520, 82, (255, 255, 255), box=(190, 30, 20, 255))
os.makedirs("out", exist_ok=True)
im.convert("RGB").save("out/thumb.jpg", quality=90)
