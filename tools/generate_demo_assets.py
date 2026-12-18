#!/usr/bin/env python3
"""
AFU FX 演示素材生成脚本（原创程序化图形，不依赖任何第三方美术素材）。

用法：
    python generate_demo_assets.py

需要 Pillow。输出到 ../game/demo/assets/：
    hero_base_plain.png / hero_base_coat.png / hero_glasses.png / hero_blush.png
    cast_left.png / cast_right.png
    texture_glow.png   —— 非纯色混合层用的程序化彩色纹理
    mask_mouth.png     —— 与立绘画布同尺寸的 alpha 遮罩（只作用于嘴/脸颊区域）
    bg_demo.png        —— 1920x1080 演示背景
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 960, 1080
SS = 3  # supersampling factor for smooth edges
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "demo", "assets"))


def s(v):
    return int(round(v * SS))


def canvas():
    return Image.new("RGBA", (s(W), s(H)), (0, 0, 0, 0))


def finish(img, name):
    out = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(OUT, name)
    out.save(path)
    print("wrote", path, out.size)


MINT = dict(
    body=(121, 214, 192, 255), light=(196, 246, 229, 255), accent=(255, 188, 107, 255),
    panel=(30, 40, 60, 255), eye=(232, 255, 250, 255), outline=(24, 34, 48, 255),
    coat=(91, 110, 225, 255), coat_light=(158, 172, 255, 255),
)
PEACH = dict(
    body=(255, 166, 137, 255), light=(255, 219, 201, 255), accent=(95, 200, 245, 255),
    panel=(48, 30, 42, 255), eye=(255, 249, 236, 255), outline=(46, 28, 38, 255),
    coat=(70, 140, 190, 255), coat_light=(150, 214, 242, 255),
)
VIOLET = dict(
    body=(160, 165, 255, 255), light=(212, 219, 255, 255), accent=(255, 210, 120, 255),
    panel=(26, 34, 62, 255), eye=(240, 244, 255, 255), outline=(22, 28, 54, 255),
    coat=(255, 150, 120, 255), coat_light=(255, 200, 172, 255),
)
PINK = (255, 130, 160)


def rr(d, x0, y0, x1, y1, radius, fill, outline=None, width=0):
    d.rounded_rectangle((s(x0), s(y0), s(x1), s(y1)), radius=s(radius), fill=fill,
                        outline=outline, width=s(width))


def ell(d, x0, y0, x1, y1, fill, outline=None, width=0):
    d.ellipse((s(x0), s(y0), s(x1), s(y1)), fill=fill, outline=outline, width=s(width))


def mixc(c1, c2, t):
    """Opaque RGBA color: linear mix of two RGB colors.

    ImageDraw draws RGBA fills by overwriting pixels (no alpha blending), so all
    highlights on the opaque mascot body must be opaque colors — semi-transparent
    fills would punch translucent holes into the sprite and break the silhouette.
    Translucent colors are only used on the separate overlay layers (glasses/blush).
    """
    return tuple(int(round(c1[i] * (1 - t) + c2[i] * t)) for i in range(3)) + (255,)


def line(d, pts, fill, width):
    d.line([(s(x), s(y)) for x, y in pts], fill=fill, width=s(width), joint="curve")


def draw_glasses(d, pal):
    """Only glasses (transparent overlay)."""
    for cx in (412, 548):
        ell(d, cx - 88, 404, cx + 88, 580, (190, 238, 255, 46), outline=pal["outline"], width=13)
        # lens highlight
        d.arc((s(cx - 62), s(424), s(cx + 62), s(560)), 200, 260, fill=(255, 255, 255, 170), width=s(8))
    line(d, [(497, 470), (514, 458), (531, 462)], pal["outline"], 12)
    line(d, [(324, 450), (285, 430)], pal["outline"], 12)
    line(d, [(636, 450), (675, 430)], pal["outline"], 12)
    ell(d, 479, 452, 495, 468, (245, 250, 255, 190))


def draw_blush(d):
    """Only the 'blush / fluster' face effect (transparent overlay)."""
    for x0, x1 in ((312, 392), (568, 648)):
        ell(d, x0, 552, x1, 604, (255, 105, 140, 165))
        ell(d, x0 + 12, 562, x1 - 16, 586, (255, 170, 185, 120))
    # little steam / sparkle marks above the head
    for x, y in ((300, 330), (336, 300), (636, 318), (666, 346)):
        line(d, [(x - 12, y + 14), (x, y - 8), (x + 12, y + 14)], (255, 245, 210, 220), 8)


def draw_mascot(pal, coat=False, glasses=False, blush=False, overlay_only=None):
    img = canvas()
    d = ImageDraw.Draw(img)
    ol = pal["outline"]

    if overlay_only == "glasses":
        draw_glasses(d, pal)
        return finish(img, "hero_glasses.png")
    if overlay_only == "blush":
        draw_blush(d)
        return finish(img, "hero_blush.png")

    # antenna
    line(d, [(480, 232), (480, 102)], ol, 16)
    ell(d, 446, 60, 514, 126, pal["accent"], outline=ol, width=10)
    ell(d, 462, 74, 484, 92, mixc(pal["accent"], (255, 255, 255, 255), 0.5))

    # ears behind body
    for x0, x1 in ((270, 418), (542, 690)):
        ell(d, x0, 118, x1, 340, ol)
        ell(d, x0 + 15, 134, x1 - 15, 326, pal["body"])
        ell(d, x0 + 48, 180, x1 - 58, 290, pal["light"])

    # arms behind torso
    for x0, x1 in ((92, 252), (708, 868)):
        rr(d, x0, 588, x1, 900, 76, ol)
        rr(d, x0 + 13, 600, x1 - 13, 886, 64, pal["body"])
        ell(d, x0 + 22, 770, x1 - 22, 890, pal["light"])

    # feet behind body bottom
    for x0, x1 in ((258, 418), (542, 702)):
        ell(d, x0, 978, x1, 1092, ol)
        ell(d, x0 + 12, 976, x1 - 12, 1078, pal["body"])

    # body
    rr(d, 216, 206, 744, 1058, 252, ol)
    rr(d, 229, 219, 731, 1046, 238, pal["body"])
    # belly patch + soft highlight
    ell(d, 342, 706, 618, 1000, pal["light"])
    ell(d, 372, 732, 500, 800, mixc(pal["light"], (255, 255, 255, 255), 0.5))
    # body top highlight
    ell(d, 290, 246, 424, 332, mixc(pal["body"], (255, 255, 255, 255), 0.28))

    # face visor
    rr(d, 304, 342, 656, 646, 156, ol)
    rr(d, 317, 354, 643, 634, 146, pal["panel"])
    # inner glow
    ell(d, 346, 378, 614, 608, mixc(pal["panel"], (90, 110, 150, 255), 0.28))

    # eyes
    for cx in (412, 548):
        ell(d, cx - 34, 446, cx + 34, 532, pal["eye"])
        ell(d, cx - 14, 470, cx + 14, 510, pal["accent"])
        ell(d, cx - 8, 476, cx + 2, 490, (255, 255, 255, 255))
    # eyebrows
    for x0, x1 in ((380, 444), (516, 580)):
        line(d, [(x0, 420), (x1, 414)], pal["light"], 7)
    # smile
    d.arc((s(438), s(524), s(522), s(596)), 20, 160, fill=pal["light"], width=s(10))
    # cheeks base subtle
    for x0, x1 in ((318, 382), (578, 642)):
        ell(d, x0, 556, x1, 588, mixc(pal["body"], (255, 140, 170, 255), 0.22))

    if coat:
        # jacket / coat variant (covers torso below the visor; stays inside body silhouette)
        rr(d, 276, 646, 684, 1040, 92, ol)
        rr(d, 288, 656, 672, 1028, 82, pal["coat"])
        # collar
        rr(d, 352, 642, 608, 710, 30, ol)
        rr(d, 360, 650, 600, 702, 24, pal["coat_light"])
        # buttons
        for y in (762, 842, 922):
            ell(d, 462, y, 498, y + 36, ol)
            ell(d, 468, y + 6, 492, y + 30, pal["accent"])
        # pocket lines
        line(d, [(588, 800), (640, 800), (640, 846)], ol, 7)
        line(d, [(322, 800), (350, 800)], ol, 7)
        # star badge
        cx, cy, r = 366, 748, 22
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rad = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        d.polygon([(s(x), s(y)) for x, y in pts], fill=pal["accent"], outline=ol)

    if glasses:
        draw_glasses(d, pal)
    if blush:
        draw_blush(d)

    # soft overall outline glow? keep crisp; downsample does antialias
    return img


def save_full(img, name):
    finish(img, name)


def make_texture():
    size = 512
    img = Image.new("RGB", (size, size), (206, 72, 102))
    d = ImageDraw.Draw(img)
    # diagonal soft bands
    for i in range(-size, size * 2, 96):
        d.polygon([(i, 0), (i + 46, 0), (i + 46 + size, size), (i + size, size)], fill=(244, 124, 160))
    # big glow blobs
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    random.seed(7)
    for cx, cy, r, col in (
        (120, 130, 110, (255, 210, 100, 210)),
        (390, 160, 90, (110, 230, 255, 190)),
        (260, 360, 130, (255, 150, 80, 170)),
        (440, 390, 70, (170, 255, 210, 150)),
    ):
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    overlay = overlay.filter(ImageFilter.GaussianBlur(22))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    # sparkle dots
    d2 = ImageDraw.Draw(img)
    for _ in range(46):
        x, y = random.randint(20, size - 20), random.randint(20, size - 20)
        r = random.choice((2, 3, 4, 6))
        d2.ellipse((x - r, y - r, x + r, y + r), fill=(255, 250, 235))
    img.save(os.path.join(OUT, "texture_glow.png"))
    print("wrote", os.path.join(OUT, "texture_glow.png"), img.size)


def make_mask():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # mouth + cheek area in the face visor (same canvas as the layered hero)
    d.ellipse((426, 560, 538, 616), fill=(255, 255, 255, 255))
    d.ellipse((350, 548, 402, 584), fill=(255, 255, 255, 225))
    d.ellipse((558, 548, 610, 584), fill=(255, 255, 255, 225))
    img.save(os.path.join(OUT, "mask_mouth.png"))
    print("wrote", os.path.join(OUT, "mask_mouth.png"), img.size)


def make_bg():
    w, h = 1920, 1080
    img = Image.new("RGB", (w, h))
    px = img.load()
    top = (24, 28, 46)
    bottom = (52, 42, 78)
    for y in range(h):
        t = y / (h - 1)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = col
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    random.seed(11)
    for _ in range(120):
        x = random.randint(0, w - 1)
        y = random.randint(0, int(h * 0.72))
        r = random.choice((1, 1, 1, 2, 2, 3))
        a = random.randint(120, 240)
        od.ellipse((x - r, y - r, x + r, y + r), fill=(235, 242, 255, a))
    # soft horizon orbs
    for cx, cy, r, col in ((360, 820, 240, (80, 130, 220, 100)), (1520, 780, 280, (205, 110, 190, 90)),
                           (1030, 940, 260, (90, 210, 190, 70))):
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    ov = ov.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    # a thin horizon glow line
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(900, 1010):
        a = int(70 * (1 - abs(y - 960) / 60))
        d.line((0, y, w, y), fill=(180, 160, 255, max(0, a)))
    img.save(os.path.join(OUT, "bg_demo.png"))
    print("wrote", os.path.join(OUT, "bg_demo.png"), img.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    save_full(draw_mascot(MINT), "hero_base_plain.png")
    save_full(draw_mascot(MINT, coat=True), "hero_base_coat.png")
    draw_mascot(MINT, overlay_only="glasses")
    draw_mascot(MINT, overlay_only="blush")
    save_full(draw_mascot(PEACH), "cast_left.png")
    save_full(draw_mascot(VIOLET, coat=True), "cast_right.png")
    make_texture()
    make_mask()
    make_bg()


if __name__ == "__main__":
    main()
