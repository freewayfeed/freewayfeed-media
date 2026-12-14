"""freewayfeed graphics kit.

Usage:
  python3 tools/ff.py breaking  out.jpg '{"headline": "...", "sub": "...", "tag": "405 FWY", "source": "KTLA"}'
  python3 tools/ff.py spotted   out.jpg '{"title": "...", "caption": "...", "credit": "@user", "photo": "path/or/empty"}'
  python3 tools/ff.py poll      out.jpg '{"question": "...", "a": "...", "b": "..."}'
  python3 tools/ff.py card       out.jpg '{"text": "...", "tag": "BREAKING" (optional), "photo": "path" (optional), "credit": "..." (optional)}'   -> 1080x1350 feed post
  python3 tools/ff.py card_story out.jpg  (same fields) -> 1080x1920 story
card / card_story are the MAIN house style. The others are older sunset templates.
"""
import json, math, random, sys, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H = 1080, 1920
GF = "/usr/share/fonts/truetype/google-fonts/ofl/"
IF = "/usr/share/fonts/opentype/inter/"
SIL = (22, 8, 38)
INK = (15, 5, 25)
WHITE = (255, 255, 255)
GOLD = (255, 210, 70)
PINK = (255, 60, 120)
RED = (230, 30, 50)
CREAM = (255, 225, 200)


def anton(s): return ImageFont.truetype(GF + "anton/Anton-Regular.ttf", s)
def inter(w, s): return ImageFont.truetype(IF + f"Inter-{w}.otf", s)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def scene(horizon=1380, sun_y=1180, sun_r=300, seed=7, dim_top=0.0):
    """LA sunset scene: sky, striped sun, skyline, overpass, palms."""
    rnd = random.Random(seed)
    stops = [(0.0, (28, 10, 64)), (0.32, (120, 28, 120)), (0.52, (235, 70, 110)),
             (0.66, (255, 140, 70)), (0.74, (255, 205, 110)), (1.0, (255, 205, 110))]
    ys = np.arange(H) / H
    col = np.zeros((H, 3))
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]; t1, c1 = stops[i + 1]
        m = (ys >= t0) & (ys <= t1)
        f = ((ys[m] - t0) / (t1 - t0))[:, None]
        col[m] = np.array(c0) + (np.array(c1) - np.array(c0)) * f
    arr = np.repeat(col[:, None, :], W, axis=1).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    # sun
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    cx = W // 2
    md.ellipse([cx - sun_r, sun_y - sun_r, cx + sun_r, sun_y + sun_r], fill=255)
    gy, gh = sun_y - 30, 8
    while gy < sun_y + sun_r:
        md.rectangle([0, gy, W, gy + gh], fill=0)
        gy += 36; gh += 3
    sy = np.clip((np.arange(H) - (sun_y - sun_r)) / (2 * sun_r), 0, 1)[:, None]
    suncol = (np.array((255, 235, 120)) + (np.array((255, 80, 120)) - np.array((255, 235, 120))) * sy)
    sun_img = Image.fromarray(np.repeat(suncol[:, None, :], W, axis=1).astype(np.uint8), "RGB")
    glow = mask.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(15)).resize((W, H))
    img.paste(Image.new("RGB", (W, H), (255, 170, 120)), (0, 0), glow.point(lambda v: v // 3))
    img.paste(sun_img, (0, 0), mask)
    d = ImageDraw.Draw(img)

    # skyline
    x = 0
    while x < W:
        bw = rnd.randint(40, 110)
        bh = rnd.randint(60, 260) if not (380 < x < 560) else rnd.randint(260, 420)
        d.rectangle([x, horizon - bh, x + bw, horizon], fill=(60, 20, 70))
        for wy in range(horizon - bh + 14, horizon - 10, 22):
            for wx in range(x + 8, x + bw - 8, 16):
                if rnd.random() < 0.18:
                    d.rectangle([wx, wy, wx + 5, wy + 8], fill=(255, 190, 120))
        x += bw + rnd.randint(2, 10)
    d.rectangle([0, horizon, W, H], fill=SIL)

    # overpass + light trails
    oy = horizon + 60
    d.rectangle([0, oy, W, oy + 50], fill=(40, 16, 56))
    d.rectangle([0, oy - 10, W, oy + 2], fill=(70, 30, 90))
    for px in range(60, W, 240):
        d.rectangle([px, oy + 50, px + 34, H], fill=(34, 12, 48))
    for i in range(26):
        lx = rnd.randint(0, W - 60)
        c = (255, 60, 60) if i % 2 else (255, 240, 200)
        d.rounded_rectangle([lx, oy + 12 + (i % 2) * 14, lx + rnd.randint(30, 70), oy + 18 + (i % 2) * 14],
                            radius=3, fill=c)

    def palm(bx, by, height, lean, sc):
        pts = [(bx + lean * (i / 40) ** 2, by - height * i / 40) for i in range(41)]
        for i in range(40):
            d.line([pts[i], pts[i + 1]], fill=SIL, width=int((26 - 12 * i / 40) * sc))
        top = pts[-1]
        for ang in [-170, -140, -110, -70, -40, -10, 200, 160, 20]:
            a = math.radians(ang); L = rnd.randint(170, 230) * sc
            fr = [(top[0] + math.cos(a) * L * j / 15, top[1] + math.sin(a) * L * j / 15 + L * 0.55 * (j / 15) ** 2)
                  for j in range(16)]
            up = [(p[0], p[1] - 16 * sc * math.sin(math.pi * k / 15)) for k, p in enumerate(fr)]
            lo = [(p[0], p[1] + 10 * sc * math.sin(math.pi * k / 15)) for k, p in enumerate(fr)]
            d.polygon(up + lo[::-1], fill=SIL)

    palm(110, H, H - horizon + 330, 60, 1.05)
    palm(980, H, H - horizon + 250, -70, 0.95)
    palm(820, H, H - horizon + 90, -30, 0.65)

    if dim_top:
        ov = np.zeros((H, W), np.uint8)
        ramp = np.clip(1 - np.arange(H) / (horizon * 0.95), 0, 1) * 255 * dim_top
        ov[:] = ramp[:, None].astype(np.uint8)
        img.paste(Image.new("RGB", (W, H), INK), (0, 0), Image.fromarray(ov, "L"))
    return img


def slanted(img, text, fnt, fill, cx, top, stroke=12, shear=0.18, sh=(12, 12), outline=INK):
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    b = tmp.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    tw, th = b[2] - b[0] + 80, b[3] - b[1] + 80
    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ox, oy = 40 - b[0], 40 - b[1]
    ld.text((ox + sh[0], oy + sh[1]), text, font=fnt, fill=outline, stroke_width=stroke, stroke_fill=outline)
    ld.text((ox, oy), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=outline)
    layer = layer.transform((tw + int(th * shear), th), Image.AFFINE, (1, shear, -th * shear, 0, 1, 0),
                            resample=Image.BICUBIC)
    img.paste(layer, (int(cx - layer.width / 2), top), layer)
    return layer.height


def banner(img, text, y, fill=PINK, size=84, width=None):
    f = anton(size)
    tw = ImageDraw.Draw(img).textlength(text, font=f)
    bw = int(width or tw + 140); bh = int(size * 1.6)
    b = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(b)
    sk = int(bh * 0.27)
    bd.polygon([(sk, 0), (bw, 0), (bw - sk, bh), (0, bh)], fill=fill + (255,))
    bd.text(((bw - tw) / 2, (bh - size * 1.32) / 2), text, font=f, fill=WHITE)
    img.paste(b, ((W - bw) // 2, y), b)
    return bh


def wrap_fit(d, text, fontfn, maxw, maxlines, start, minsize):
    s = start
    while s >= minsize:
        f = fontfn(s)
        words, lines, cur = text.split(), [], ""
        for w_ in words:
            t = (cur + " " + w_).strip()
            if d.textlength(t, font=f) <= maxw:
                cur = t
            else:
                lines.append(cur); cur = w_
        lines.append(cur)
        if len(lines) <= maxlines and all(d.textlength(l, font=f) <= maxw for l in lines):
            return f, lines, s
        s -= 6
    return fontfn(minsize), textwrap.wrap(text, 18)[:maxlines], minsize


def center(d, text, y, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def footer(img, y=1800):
    d = ImageDraw.Draw(img)
    f = inter("Black", 40)
    t = "@FREEWAYFEED"
    tw = d.textlength(t, font=f)
    d.rounded_rectangle([W / 2 - tw / 2 - 34, y, W / 2 + tw / 2 + 34, y + 72], radius=36, fill=GOLD)
    center(d, t, y + 12, f, INK)


def breaking(c):
    img = scene(horizon=1500, sun_y=1330, sun_r=260, seed=11, dim_top=0.55)
    d = ImageDraw.Draw(img)
    banner(img, "BREAKING", 150, fill=RED, size=110)
    if c.get("tag"):
        tf = inter("Black", 40)
        tag = c["tag"].upper()
        tw = d.textlength(tag, font=tf)
        d.rounded_rectangle([W / 2 - tw / 2 - 30, 370, W / 2 + tw / 2 + 30, 436], radius=33, outline=GOLD, width=4)
        center(d, tag, 380, tf, GOLD)
    # headline card
    f, lines, s = wrap_fit(d, c["headline"].upper(), anton, 880, 4, 150, 80)
    lh = int(s * 1.18)
    top = 500
    for i, l in enumerate(lines):
        slanted(img, l, f, WHITE, W / 2, top + i * lh, stroke=10, shear=0.12, sh=(9, 9))
    y = top + len(lines) * lh + 70
    if c.get("sub") or c.get("source"):
        sf, slines, ss = wrap_fit(d, c.get("sub", ""), lambda s_: inter("Bold", s_), 880, 4, 50, 36)
        pad, lh2 = 34, int(ss * 1.35)
        extra = 56 if c.get("source") else 0
        bh = (len(slines) * lh2 if c.get("sub") else 0) + pad * 2 + extra
        d.rounded_rectangle([70, y, W - 70, y + bh], radius=28, fill=INK)
        if c.get("sub"):
            for i, l in enumerate(slines):
                center(d, l, y + pad + i * lh2, sf, CREAM)
        if c.get("source"):
            center(d, "Source: " + c["source"], y + bh - pad - 40, inter("SemiBold", 32), (200, 180, 215))
    footer(img)
    return img


def spotted(c):
    img = scene(horizon=1560, sun_y=1420, sun_r=240, seed=23, dim_top=0.45)
    d = ImageDraw.Draw(img)
    slanted(img, "SPOTTED", anton(190), WHITE, W / 2, 90, stroke=12, sh=(12, 12))
    banner(img, "IN LA", 380, fill=PINK, size=80)
    # photo frame
    fx0, fy0, fx1, fy1 = 90, 560, W - 90, 1330
    photo = c.get("photo")
    if photo:
        p = ImageOps.fit(Image.open(photo).convert("RGB"), (fx1 - fx0, fy1 - fy0))
        m = Image.new("L", p.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, p.size[0], p.size[1]], radius=36, fill=255)
        img.paste(p, (fx0, fy0), m)
    else:
        d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=36, fill=(40, 16, 56))
        for x in range(fx0 + 20, fx1 - 20, 40):
            d.line([(x, fy0 + 14), (x + 20, fy0 + 14)], fill=GOLD, width=4)
            d.line([(x, fy1 - 14), (x + 20, fy1 - 14)], fill=GOLD, width=4)
        center(d, "PHOTO / CLIP HERE", (fy0 + fy1) / 2 - 30, anton(70), (150, 110, 170))
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=36, outline=INK, width=10)
    y = fy1 + 40
    cf, cl, cs = wrap_fit(d, c.get("caption", ""), lambda s_: inter("Black", s_), 860, 3, 56, 38)
    extra = 54 if c.get("credit") else 0
    bh = (len(cl) * int(cs * 1.3) if c.get("caption") else 0) + 56 + extra
    d.rounded_rectangle([90, y, W - 90, y + bh], radius=28, fill=INK)
    if c.get("caption"):
        for i, l in enumerate(cl):
            center(d, l, y + 28 + i * int(cs * 1.3), cf, WHITE)
    if c.get("credit"):
        center(d, "Credit: " + c["credit"], y + bh - 28 - 42, inter("Bold", 34), GOLD)
    footer(img)
    return img


def poll(c):
    img = scene(horizon=1620, sun_y=1480, sun_r=230, seed=5, dim_top=0.5)
    d = ImageDraw.Draw(img)
    slanted(img, "HOT TAKE", anton(170), GOLD, W / 2, 110, stroke=12, sh=(12, 12))
    f, lines, s = wrap_fit(d, c["question"], lambda s_: inter("Black", s_), 900, 4, 84, 50)
    y = 420
    for l in lines:
        center(d, l, y, f, WHITE)
        y += int(s * 1.25)
    y += 50
    for label, txt, col in (("A", c["a"], PINK), ("B", c["b"], (60, 140, 255))):
        d.rounded_rectangle([90, y, W - 90, y + 190], radius=40, fill=INK)
        d.rounded_rectangle([110, y + 25, 250, y + 165], radius=30, fill=col)
        lf = anton(100)
        d.text((180 - d.textlength(label, font=lf) / 2, y + 22), label, font=lf, fill=WHITE)
        of, ol, os_ = wrap_fit(d, txt, lambda s_: inter("Black", s_), 640, 2, 60, 36)
        ty = y + 95 - len(ol) * int(os_ * 1.2) / 2
        for l in ol:
            d.text((290, ty), l, font=of, fill=WHITE)
            ty += int(os_ * 1.2)
        y += 230
    rf = inter("Black", 42); rt = "REPLY A OR B TO THIS STORY"
    rw = d.textlength(rt, font=rf)
    d.rounded_rectangle([W / 2 - rw / 2 - 36, y + 10, W / 2 + rw / 2 + 36, y + 86], radius=38, fill=PINK)
    center(d, rt, y + 23, rf, WHITE)
    footer(img)
    return img


# ---------------- card style (text post + photo, social-card look) ----------------
def avatar(size):
    a = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(a)
    S = size * 4
    d.ellipse([0, 0, S - 1, S - 1], fill=GOLD + (255,))
    # freeway-shield shape
    sw, sh_ = S * 0.56, S * 0.6
    x0, y0 = (S - sw) / 2, S * 0.2
    d.rounded_rectangle([x0, y0, x0 + sw, y0 + sh_ * 0.55], radius=S * 0.06, fill=INK + (255,))
    d.polygon([(x0, y0 + sh_ * 0.4), (x0 + sw, y0 + sh_ * 0.4), (S / 2, y0 + sh_)], fill=INK + (255,))
    f = anton(int(S * 0.3))
    t = "FF"
    tw = d.textlength(t, font=f)
    d.text(((S - tw) / 2, y0 + S * 0.01), t, font=f, fill=GOLD + (255,))
    return a.resize((size, size), Image.LANCZOS)


def card(c, story=False):
    """White social card: avatar + name + handle, post text, rounded photo."""
    CW, CH = (1080, 1920) if story else (1080, 1350)
    BG = (255, 255, 255)
    TXT = (15, 20, 25)
    GREY = (83, 100, 113)
    img = Image.new("RGB", (CW, CH), BG)
    d = ImageDraw.Draw(img)
    M = 70
    top = 200 if story else 70
    av = 150 if story else 120
    k = 1.25 if story else 1.0
    img.paste(avatar(av), (M, top), avatar(av))
    d.text((M + av + 28, top + int(14 * k)), "Freeway Feed", font=inter("Bold", int(46 * k)), fill=TXT)
    d.text((M + av + 28, top + int(72 * k)), "@freewayfeed", font=inter("Regular", int(38 * k)), fill=GREY)
    y = top + av + 44
    text = c["text"]
    tag = c.get("tag")  # e.g. BREAKING
    maxw = CW - 2 * M
    # fit text: 2-6 lines
    for size in range(int(60 * k), 33, -2):
        f = inter("Regular", size)
        fb = inter("Bold", size)
        words = ([tag.upper() + ":"] if tag else []) + text.split()
        lines, cur = [], []
        for w_ in words:
            trial = cur + [w_]
            lw = sum(d.textlength(x + " ", font=(fb if (tag and i == 0 and not lines) else f)) for i, x in enumerate(trial))
            if lw <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur); cur = [w_]
        lines.append(cur)
        lh = int(size * 1.38)
        photo_min = (CH - 220 if story else CH - 70) - (y + len(lines) * lh + 36)
        if len(lines) <= 6 and photo_min >= (520 if not story else 820):
            break
    for li, ln in enumerate(lines):
        x = M
        for i, w_ in enumerate(ln):
            is_tag = tag and li == 0 and i == 0
            ff_ = fb if is_tag else f
            d.text((x, y), w_, font=ff_, fill=(RED if is_tag else TXT))
            x += d.textlength(w_ + " ", font=ff_)
        y += lh
    y += 24
    # photo
    pb = (CH - 200) if story else (CH - 70)
    box = (CW - 2 * M, pb - y)
    if c.get("photo"):
        ph = ImageOps.fit(Image.open(c["photo"]).convert("RGB"), box, centering=(0.5, 0.4))
    else:
        ph = ImageOps.fit(scene(seed=3), box, centering=(0.5, 0.62))
    m = Image.new("L", box, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, box[0], box[1]], radius=34, fill=255)
    img.paste(ph, (M, y), m)
    ImageDraw.Draw(img).rounded_rectangle([M, y, M + box[0], y + box[1]], radius=34, outline=(225, 230, 235), width=2)
    if c.get("credit"):
        d.text((M, pb + 14), "Photo: " + c["credit"], font=inter("Regular", 30), fill=GREY)
    return img


if __name__ == "__main__":
    kind, out, data = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
    {"breaking": breaking, "spotted": spotted, "poll": poll,
     "card": lambda c: card(c), "card_story": lambda c: card(c, story=True)}[kind](data).save(out, "JPEG", quality=90)
