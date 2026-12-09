"""Renders carousel JSON into 1080x1350 JPG slides with Pillow (no browser needed).

Layout rules (so slides always look aligned):
  * heading is always at the same top position, followed by a fixed gap
  * content is scaled up/down in small steps until it fits above the footer
  * any leftover vertical space is spread evenly between items (never dumped at the bottom)
"""
import json
from functools import lru_cache
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())
C = dict(CFG["colors"])
W, H, M = 1080, 1350, 72
TOP, BOTTOM = 215, H - 140
HEAD_GAP = 38
FONT_DIR = ROOT / "assets" / "fonts"
FONT_FILES = {
    "head": ("Anton-Regular.ttf", "ofl/anton/Anton-Regular.ttf"),
    "reg": ("Poppins-Regular.ttf", "ofl/poppins/Poppins-Regular.ttf"),
    "semi": ("Poppins-SemiBold.ttf", "ofl/poppins/Poppins-SemiBold.ttf"),
    "bold": ("Poppins-Bold.ttf", "ofl/poppins/Poppins-Bold.ttf"),
}
# per-pass layout state
_top, _gx, _ng = TOP, 0, 0


def ensure_fonts():
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    for name, path in FONT_FILES.values():
        p = FONT_DIR / name
        if not p.exists():
            r = requests.get(f"https://raw.githubusercontent.com/google/fonts/main/{path}", timeout=60)
            r.raise_for_status()
            p.write_bytes(r.content)


@lru_cache(maxsize=None)
def font(kind, size):
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[kind][0]), int(size))


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in str(text).split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def lh(f, k=1.35):
    return int(f.size * k)


def ctext(d, cx, cy, text, f, fill):
    """Draw text optically centred on (cx, cy)."""
    b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2), text, font=f, fill=fill)


def para(d, x, y, text, f, fill, maxw, k=1.35):
    for line in wrap(d, text, f, maxw):
        d.text((x, y), line, font=f, fill=fill)
        y += lh(f, k)
    return y


def pill(d, x, y, text, f, bg, fg, px=26, py=12, r=None):
    w = d.textlength(text, font=f)
    h = f.size + py * 2
    d.rounded_rectangle([x, y, x + w + px * 2, y + h], radius=r or h // 2, fill=bg)
    ctext(d, x + px + w / 2, y + h / 2, text, f, fg)
    return x + w + px * 2, y + h


def card(d, box, fill=None, outline=None, r=28, width=3):
    d.rounded_rectangle(box, radius=r, fill=fill or C["card"], outline=outline or C["border"], width=width)


ACCENTS = lambda i: [C["blue"], C["yellow"], C["teal"]][i % 3]
ACC_FG = lambda i: ["#FFFFFF", C["ink"], C["ink"]][i % 3]


def logo_mark(size):
    p = ROOT / "assets" / "logo.png"
    if p.exists():
        im = Image.open(p).convert("RGBA")
        im.thumbnail((size, size))
        return im
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size - 1, size - 1], fill=C["ink"])
    ctext(d, size / 2, size / 2, "D", font("head", int(size * 0.62)), C["teal"])
    return im


def base(idx, total):
    img = Image.new("RGB", (W, H), C["bg"])
    d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=C["grid"], width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=C["grid"], width=1)
    lg = logo_mark(92)
    img.paste(lg, (M, 56 + (92 - lg.size[1]) // 2), lg)
    d.text((M + 112, 70), CFG["handle"], font=font("bold", 36), fill=C["ink"])
    d.text((M + 112, 118), CFG["course_name"], font=font("reg", 23), fill=C["muted"])
    cf = font("semi", 28)
    label = f"{idx}/{total}"
    tw = d.textlength(label, font=cf)
    d.rounded_rectangle([W - M - tw - 44, 72, W - M, 128], radius=28, fill="#3B3B3B")
    ctext(d, W - M - tw / 2 - 22, 100, label, cf, "#FFFFFF")
    d.line([(M, H - 105), (W - M, H - 105)], fill=C["ink"], width=3)
    d.text((M, H - 80), f"{CFG['brand_name'].upper()} · {CFG['course_name'].upper()}", font=font("semi", 22), fill=C["ink"])
    if idx < total:
        sf = font("bold", 24)
        sw = d.textlength("Swipe", font=sf)
        ax = W - M - 36
        d.text((ax - 12 - sw, H - 82), "Swipe", font=sf, fill=C["ink"])
        d.line([(ax, H - 68), (ax + 34, H - 68)], fill=C["ink"], width=4)
        d.line([(ax + 22, H - 78), (ax + 34, H - 68), (ax + 22, H - 58)], fill=C["ink"], width=4, joint="curve")
    return img, d


def heading(d, y, text, hl=None, s=1.0, size=92):
    s = min(s, 1.1)
    f = font("head", size * s)
    for line in wrap(d, text.upper(), f, W - 2 * M):
        d.text((M, y), line, font=f, fill=C["ink"])
        y += int(f.size * 1.12)
    if hl:
        y += 10
        hf = font("head", size * s * 0.9)
        for line in wrap(d, hl.upper(), hf, W - 2 * M - 60):
            tw = d.textlength(line, font=hf)
            bh = int(hf.size * 1.3)
            d.rounded_rectangle([M, y, M + tw + 48, y + bh], radius=18, fill=C["blue"])
            ctext(d, M + 24 + tw / 2, y + bh / 2 + 2, line, hf, "#FFFFFF")
            y += bh + 10
        y -= 10
    return y + HEAD_GAP


def gaps(n):
    global _ng
    _ng += n


# ---------------------------------------------------------------- slide types
def s_cover(img, d, sl, s):
    y = _top
    pill(d, M, y, sl.get("kicker", "COMPLETE COURSE · SAVE THIS").upper(), font("bold", 28), C["yellow"], C["ink"])
    y += 130
    f = font("head", 190 * s)
    for line in wrap(d, sl["title"].upper(), f, W - 2 * M):
        d.text((M, y), line, font=f, fill=C["ink"])
        y += int(f.size * 1.08)
    if sl.get("highlight"):
        hf = font("head", 150 * s)
        for line in wrap(d, sl["highlight"].upper(), hf, W - 2 * M):
            d.text((M, y), line, font=hf, fill=C["blue"])
            y += int(hf.size * 1.08)
        d.rounded_rectangle([M, y + 24, M + 520, y + 36], radius=6, fill=C["yellow"])
        y += 76
    if sl.get("subtitle"):
        y = para(d, M, y + 10, sl["subtitle"], font("semi", 38 * s), C["ink"], W - 2 * M - 40)
    return y


def s_callout(img, d, sl, s):
    y = heading(d, _top, sl["heading"], sl.get("highlight"), s) if sl.get("heading") else _top
    sf = font("bold", 50 * s)
    lines = wrap(d, sl["statement"], sf, W - 2 * M - 88)
    hbox = len(lines) * lh(sf, 1.3) + 76
    d.rounded_rectangle([M, y, W - M, y + hbox], radius=36, fill=C["blue"])
    ty = y + 38
    for line in lines:
        d.text((M + 44, ty), line, font=sf, fill="#FFFFFF")
        ty += lh(sf, 1.3)
    y += hbox + 40
    pf = font("semi", 34 * s)
    pts = sl.get("points", [])
    gaps(len(pts))
    for i, p in enumerate(pts):
        pl = wrap(d, p, pf, W - 2 * M - 84)
        h = len(pl) * lh(pf, 1.3)
        first_cy = y + lh(pf, 1.3) / 2
        d.ellipse([M, first_cy - 26, M + 52, first_cy + 26], fill=ACCENTS(i + 1))
        ctext(d, M + 26, first_cy, str(i + 1), font("bold", 28), ACC_FG(i + 1))
        ty = y
        for line in pl:
            d.text((M + 78, ty), line, font=pf, fill=C["ink"])
            ty += lh(pf, 1.3)
        y += max(h, 56) + 22 + _gx
    return y - 22


def s_cards(img, d, sl, s):
    y = heading(d, _top, sl["heading"], sl.get("highlight"), s)
    if sl.get("intro"):
        y = para(d, M, y - 14, sl["intro"], font("semi", 32 * s), C["ink"], W - 2 * M) + 20
    items = sl["items"]
    if len(items) >= 6:  # two-column grid
        gap = 22
        cw = (W - 2 * M - gap) // 2
        tf, bf = font("bold", 33 * s), font("reg", 28 * s)
        gaps(len(items) // 2)
        for r in range(0, len(items), 2):
            pair = items[r:r + 2]
            laid = []
            for it in pair:
                tl = wrap(d, it["title"], tf, cw - 28 - 64 - 20 - 24)
                bl = wrap(d, it.get("text", ""), bf, cw - 56)
                top_h = max(64, len(tl) * lh(tf, 1.25))
                laid.append((tl, bl, top_h, 28 + top_h + 14 + len(bl) * lh(bf, 1.3) + 28))
            rh = max(l[3] for l in laid)
            for c, (tl, bl, top_h, _) in enumerate(laid):
                x = M + c * (cw + gap)
                n = r + c
                card(d, [x, y, x + cw, y + rh])
                d.ellipse([x + 28, y + 28, x + 92, y + 92], fill=ACCENTS(n))
                ctext(d, x + 60, y + 60, str(n + 1), font("bold", 30), ACC_FG(n))
                ty = y + 28 + (top_h - len(tl) * lh(tf, 1.25)) / 2 + (64 - top_h) / 2 if top_h == 64 else y + 28
                if top_h == 64:
                    ty = y + 60 - len(tl) * lh(tf, 1.25) / 2
                for line in tl:
                    d.text((x + 112, ty), line, font=tf, fill=C["ink"])
                    ty += lh(tf, 1.25)
                ty = y + 28 + top_h + 14
                for line in bl:
                    d.text((x + 28, ty), line, font=bf, fill=C["muted"])
                    ty += lh(bf, 1.3)
            y += rh + gap + _gx
        return y - gap
    tf, bf = font("bold", 36 * s), font("reg", 29 * s)
    gaps(len(items))
    for n, it in enumerate(items):
        tl = wrap(d, it["title"], tf, W - 2 * M - 160)
        bl = wrap(d, it.get("text", ""), bf, W - 2 * M - 160)
        tb = len(tl) * lh(tf, 1.25) + len(bl) * lh(bf, 1.3)
        h = max(tb + 56, 120)
        card(d, [M, y, W - M, y + h])
        d.ellipse([M + 28, y + h / 2 - 34, M + 96, y + h / 2 + 34], fill=ACCENTS(n))
        ctext(d, M + 62, y + h / 2, str(n + 1), font("bold", 32), ACC_FG(n))
        ty = y + (h - tb) / 2
        for line in tl:
            d.text((M + 124, ty), line, font=tf, fill=C["ink"])
            ty += lh(tf, 1.25)
        for line in bl:
            d.text((M + 124, ty), line, font=bf, fill=C["muted"])
            ty += lh(bf, 1.3)
        y += h + 20 + _gx
    return y - 20


def s_table(img, d, sl, s):
    y = heading(d, _top, sl["heading"], sl.get("highlight"), s)
    hdr = sl.get("headers", ["Topic", "Short note"])
    c1 = 300
    c2 = W - 2 * M - c1
    hf, bf, nf = font("bold", 31 * s), font("bold", 29 * s), font("reg", 28 * s)
    d.rectangle([M, y, W - M, y + 80], fill=C["ink"])
    ctext(d, M + 20 + d.textlength(hdr[0], font=hf) / 2, y + 40, hdr[0], hf, "#FFFFFF")
    ctext(d, M + c1 + 20 + d.textlength(hdr[1], font=hf) / 2, y + 40, hdr[1], hf, "#FFFFFF")
    y += 80
    gaps(len(sl["rows"]))
    for row in sl["rows"]:
        a = wrap(d, row[0], bf, c1 - 40)
        b = wrap(d, row[1], nf, c2 - 40)
        tb = max(len(a) * lh(bf, 1.3), len(b) * lh(nf, 1.3))
        h = tb + 44 + _gx
        ty = y + (h - tb) / 2
        for line in a:
            d.text((M + 20, ty), line, font=bf, fill=C["ink"])
            ty += lh(bf, 1.3)
        ty = y + (h - tb) / 2
        for line in b:
            d.text((M + c1 + 20, ty), line, font=nf, fill=C["ink"])
            ty += lh(nf, 1.3)
        y += h
        d.line([(M, y), (W - M, y)], fill=C["ink"], width=2)
    if sl.get("footer"):
        y += 36
        ff = font("bold", 34 * s)
        tw = d.textlength(sl["footer"], font=ff)
        bw = min(tw + 64, W - 2 * M)
        d.rounded_rectangle([M, y, M + bw, y + 84], radius=42, fill=C["yellow"])
        ctext(d, M + bw / 2, y + 42, sl["footer"], ff, C["ink"])
        y += 84
    return y


def s_action(img, d, sl, s):
    y = heading(d, _top, sl.get("heading", "Your task"), sl.get("highlight"), s, 84)
    gap = 24
    bw = (W - 2 * M - gap) // 2
    sf = font("reg", 27 * s)
    hf = font("bold", 34 * s)
    steps = [f"{i + 1}. {t}" for i, t in enumerate(sl.get("steps", []))]
    tools = sl.get("tools", [])
    sl_lines = [wrap(d, t, sf, bw - 56) for t in steps]
    tl_lines = [wrap(d, "• " + t, sf, bw - 56) for t in tools]
    h1 = 28 + lh(hf, 1.3) + 10 + sum(len(l) * lh(sf, 1.3) + 8 for l in sl_lines) + 20
    h2 = 28 + lh(hf, 1.3) + 10 + sum(len(l) * lh(sf, 1.3) + 8 for l in tl_lines) + 20
    bh = max(h1, h2)
    card(d, [M, y, M + bw, y + bh], outline=C["ink"], r=16, width=4)
    d.rounded_rectangle([M + bw + gap, y, W - M, y + bh], radius=16, fill=C["ink"])
    d.text((M + 28, y + 28), "How to learn", font=hf, fill=C["ink"])
    d.text((M + bw + gap + 28, y + 28), "Free tools", font=hf, fill="#FFFFFF")
    for x0, blocks, col in ((M + 28, sl_lines, C["ink"]), (M + bw + gap + 28, tl_lines, "#FFFFFF")):
        ty = y + 28 + lh(hf, 1.3) + 10
        for ls in blocks:
            for line in ls:
                d.text((x0, ty), line, font=sf, fill=col)
                ty += lh(sf, 1.3)
            ty += 8
    y += bh + gap + _gx
    gaps(1)
    if sl.get("task"):
        kf = font("semi", 32 * s)
        tl = wrap(d, sl["task"], kf, W - 2 * M - 56)
        th = 28 + 52 + 16 + len(tl) * lh(kf, 1.3) + 28
        card(d, [M, y, W - M, y + th], outline=C["ink"], r=16, width=4)
        pill(d, M + 28, y + 28, "PRACTICE TASK", font("bold", 26), C["ink"], "#FFFFFF", 22, 8, 10)
        ty = y + 28 + 52 + 16
        for line in tl:
            d.text((M + 28, ty), line, font=kf, fill=C["ink"])
            ty += lh(kf, 1.3)
        y += th
    return y


def s_cta(img, d, sl, s):
    y = _top
    f = font("head", 130 * s)
    for line, col in (("SAVE THIS.", C["ink"]), ("SHARE THIS.", C["ink"]), ("LEARN MORE.", C["blue"])):
        d.text((M, y), line, font=f, fill=col)
        y += int(f.size * 1.08)
    full = ROOT / "assets" / "logo_full.png"
    if full.exists():
        lg = Image.open(full).convert("RGB")
        lg.thumbnail((250, 340))
        mask = Image.new("L", lg.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, lg.size[0], lg.size[1]], radius=28, fill=255)
        img.paste(lg, (W - M - lg.size[0], _top), mask)
    y += 30
    pill(d, M, y, f"Follow {CFG['handle']} for the full course", font("bold", 33), C["yellow"], C["ink"], 30, 16)
    y += 130
    if sl.get("next"):
        nf = font("bold", 42)
        nl = wrap(d, sl["next"], nf, W - 2 * M - 72)
        ch = 36 + 34 + 16 + len(nl) * lh(nf, 1.25) + 36
        card(d, [M, y, W - M, y + ch], outline=C["ink"], r=24, width=4)
        d.text((M + 36, y + 36), "NEXT LESSON", font=font("bold", 26), fill=C["blue"])
        ty = y + 36 + 34 + 16
        for line in nl:
            d.text((M + 36, ty), line, font=nf, fill=C["ink"])
            ty += lh(nf, 1.25)
        y += ch + 40
    y = para(d, M, y, sl.get("prompt") or "Got a doubt? Drop it in the comments. I reply to every one.", font("semi", 32), C["ink"], W - 2 * M)
    return y


TYPES = {"cover": s_cover, "callout": s_callout, "cards": s_cards, "table": s_table, "action": s_action, "cta": s_cta}


def _draw(sl, idx, total, s, top, gx):
    global _top, _gx, _ng
    _top, _gx, _ng = top, gx, 0
    img, d = base(idx, total)
    end = TYPES[sl["type"]](img, d, sl, s)
    return img, end, _ng


def render_slide(sl, idx, total):
    fixed = sl["type"] in ("cover", "cta")
    scales = [1.0, 0.94, 0.88, 0.82, 0.76, 0.7, 0.64] if fixed else [round(1.5 - 0.04 * i, 2) for i in range(24)]
    for s in scales:
        img, end, ng = _draw(sl, idx, total, s, TOP, 0)
        if end <= BOTTOM:
            left = BOTTOM - end
            if fixed:  # centre the block vertically
                img, _, _ = _draw(sl, idx, total, s, TOP + int(left * 0.35), 0)
            elif ng:   # spread leftover space evenly between items
                gx = min(left // ng, 64)
                img, end2, _ = _draw(sl, idx, total, s, TOP, gx)
                if end2 > BOTTOM:
                    img, _, _ = _draw(sl, idx, total, s, TOP, 0)
            return img, False
    return img, True


def render_post(post, out_dir):
    ensure_fonts()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    slides = list(post["slides"]) + [{"type": "cta", "next": post.get("next_title", ""), "prompt": post.get("cta_prompt", "")}]
    warns = []
    for i, sl in enumerate(slides, 1):
        img, over = render_slide(sl, i, len(slides))
        if over:
            warns.append(f"slide {i} ({sl['type']}) overflows; shorten its text")
        img.save(out_dir / f"slide_{i:02d}.jpg", quality=93, subsampling=0)
    return len(slides), warns
