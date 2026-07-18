#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""玄甲门 · 电影感武侠海报 — validated pipeline (poster_core).
Demonstrates: auto-font detection, exact font fitting, bounds-checked text,
PIL-native PDF, cinematic composition. One-shot, no blind iteration.
"""
import math, random, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import poster_core as pc

random.seed(7)
SS = 2
W, H = 1080, 1620
SW, SH = W * SS, H * SS

fonts = pc.detect_chinese_fonts()
HEI = fonts["hei"]; KAI = fonts["kai"]; MONO = fonts["mono"]
assert HEI, "No Chinese font found — cannot render."

def F(p, s):
    return ImageFont.truetype(p, int(s * SS))

INK = (14, 16, 22); INK2 = (24, 28, 38)
BONE = (230, 222, 198); BONE_DIM = (165, 160, 142)
GOLD = (212, 175, 96); GOLD_BR = (242, 216, 142); GOLD_DK = (150, 118, 52)
RED = (176, 38, 30)
MOON = (236, 240, 246); WARRIOR = (10, 11, 15)

img = Image.new("RGB", (SW, SH), INK)
d = ImageDraw.Draw(img)

# ---- sky gradient (dark top -> faint horizon glow) ----
pc.vertical_gradient(img, [(0.0, (10, 12, 18)), (0.58, (44, 50, 66)), (1.0, (14, 16, 22))])

# ---- moon + halo ----
mx, my = int(SW * 0.70), int(SH * 0.24)
moon_r = int(SW * 0.075)
halo = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); hd = ImageDraw.Draw(halo)
for i in range(60, 0, -1):
    rr = moon_r * (1 + i * 0.10)
    hd.ellipse([mx - rr, my - rr, mx + rr, my + rr],
               fill=(MOON[0], MOON[1], MOON[2], int(7 * (1 - i / 60))))
img.paste(Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB"))
d.ellipse([mx - moon_r, my - moon_r, mx + moon_r, my + moon_r], fill=MOON)

# ---- god rays ----
rays = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); rd = ImageDraw.Draw(rays)
for _ in range(70):
    ang = random.uniform(0, 2 * math.pi); spread = random.uniform(0.02, 0.06)
    ln = random.uniform(SW * 0.5, SW * 1.1)
    rd.polygon([(mx, my),
                (mx + math.cos(ang - spread) * ln, my + math.sin(ang - spread) * ln),
                (mx + math.cos(ang + spread) * ln, my + math.sin(ang + spread) * ln)],
               fill=(240, 244, 250, random.randint(8, 22)))
img.paste(Image.alpha_composite(img.convert("RGBA"), rays).convert("RGB"))

# ---- mountains ----
def ridge(y_base, amp, color, seed):
    pts = [(0, SH)]; x = 0; random.seed(seed)
    while x <= SW:
        h = y_base - random.uniform(0, amp) * (0.5 + 0.5 * math.sin(x / (SW * 0.12)))
        pts.append((x, int(h))); x += int(SW * 0.04)
    pts.append((SW, SH)); ImageDraw.Draw(img).polygon(pts, fill=color)
ridge(int(SH * 0.62), int(SH * 0.13), (74, 84, 100), 11)
ridge(int(SH * 0.68), int(SH * 0.16), (54, 62, 76), 22)
ridge(int(SH * 0.75), int(SH * 0.18), (34, 40, 52), 33)

mist = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); md = ImageDraw.Draw(mist)
for (yy, hh, aa) in [(int(SH*0.60), int(SH*0.05), 70), (int(SH*0.66), int(SH*0.06), 90), (int(SH*0.72), int(SH*0.05), 60)]:
    md.rectangle([0, yy, SW, yy + hh], fill=(200, 210, 225, aa))
mist = mist.filter(ImageFilter.GaussianBlur(int(SW * 0.02)))
img.paste(Image.alpha_composite(img.convert("RGBA"), mist).convert("RGB"))

# ---- cliff + pine + warrior ----
d.polygon([(0, SH), (0, int(SH*0.80)), (int(SW*0.30), int(SH*0.74)),
           (int(SW*0.40), int(SH*0.82)), (int(SW*0.44), SH)], fill=INK2)
def pine(cx, base_y, h, col):
    dd = ImageDraw.Draw(img); tw = int(h * 0.03)
    dd.rectangle([cx - tw, base_y - h, cx + tw, base_y], fill=col)
    for i, f in enumerate([0.55, 0.75, 0.95]):
        y = base_y - h * f; w = h * 0.30 * (1 - i * 0.22)
        for s in (-1, 1):
            dd.polygon([(cx, y - h*0.16), (cx + s*w, y), (cx, y)], fill=col)
pine(int(SW*0.16), int(SH*0.80), int(SH*0.20), WARRIOR)

cx = int(SW * 0.30); fy = int(SH * 0.815); body_h = int(SH * 0.27); wd = ImageDraw.Draw(img)
wd.polygon([(cx, fy - body_h*0.55), (cx + int(SW*0.10), fy - body_h*0.30),
            (cx + int(SW*0.13), fy - body_h*0.05), (cx + int(SW*0.04), fy),
            (cx, fy - body_h*0.45)], fill=WARRIOR)
top_y = fy - body_h; waist_y = fy - body_h*0.45
wd.polygon([(cx - int(SW*0.05), fy), (cx - int(SW*0.035), waist_y),
            (cx - int(SW*0.045), top_y + int(body_h*0.18)),
            (cx + int(SW*0.045), top_y + int(body_h*0.18)),
            (cx + int(SW*0.035), waist_y), (cx + int(SW*0.05), fy)], fill=WARRIOR)
hr = int(body_h * 0.085); hcx, hcy = cx, top_y + int(body_h*0.06)
wd.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=WARRIOR)
wd.polygon([(hcx - hr*0.6, hcy - hr), (hcx - hr*0.2, hcy - hr*2.0), (hcx - hr*0.05, hcy - hr)], fill=WARRIOR)
wd.polygon([(hcx + hr*0.05, hcy - hr), (hcx + hr*0.2, hcy - hr*2.0), (hcx + hr*0.6, hcy - hr)], fill=WARRIOR)
sy = top_y + int(body_h*0.16)
wd.polygon([(cx - int(SW*0.045), sy), (cx - int(SW*0.085), sy - int(body_h*0.05)),
            (cx - int(SW*0.07), sy + int(body_h*0.05)), (cx - int(SW*0.035), sy + int(body_h*0.03))], fill=WARRIOR)
wd.polygon([(cx + int(SW*0.045), sy), (cx + int(SW*0.085), sy - int(body_h*0.05)),
            (cx + int(SW*0.07), sy + int(body_h*0.05)), (cx + int(SW*0.035), sy + int(body_h*0.03))], fill=WARRIOR)
wd.line([(cx + int(SW*0.06), fy - body_h*0.10), (cx + int(SW*0.06), fy - body_h*0.95)], fill=GOLD_DK, width=3*SS)
wd.polygon([(cx + int(SW*0.06), fy - body_h*0.92), (cx + int(SW*0.155), fy - body_h*0.82), (cx + int(SW*0.06), fy - body_h*0.72)], fill=GOLD)
wd.line([(cx + int(SW*0.052), fy - body_h*0.50), (cx + int(SW*0.052), fy + int(SH*0.02))], fill=(180, 190, 205), width=2*SS)
rim = ImageDraw.Draw(img)
rim.line([(cx + int(SW*0.045), top_y + int(body_h*0.18)), (cx + int(SW*0.035), waist_y), (cx + int(SW*0.05), fy)], fill=GOLD_BR, width=2*SS)
rim.line([(hcx + hr, hcy - hr*0.3), (hcx + hr*0.7, hcy + hr*0.6)], fill=GOLD_BR, width=2*SS)

# ---- embers ----
emb = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); ed = ImageDraw.Draw(emb)
random.seed(99)
for _ in range(140):
    ex = random.randint(0, SW); ey = random.randint(int(SH*0.10), int(SH*0.65))
    er = random.randint(1, 3) * SS; ea = random.randint(30, 120)
    ed.ellipse([ex-er, ey-er, ex+er, ey+er], fill=(GOLD_BR[0], GOLD_BR[1], GOLD_BR[2], ea))
img.paste(Image.alpha_composite(img.convert("RGBA"), emb).convert("RGB"))

# ---- vignette ----
vig = Image.new("L", (SW, SH), 0); vd = ImageDraw.Draw(vig)
vd.ellipse([-int(SW*0.18), -int(SH*0.10), int(SW*1.18), int(SH*1.10)], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(int(SW*0.18)))
img = Image.composite(img, Image.new("RGB", (SW, SH), (0, 0, 0)), vig)

# ---- downscale + TEXT (all validated) ----
img = img.resize((W, H), Image.LANCZOS)
d = ImageDraw.Draw(img)
L = pc.cinematic_layout(H)
MARGIN = 24

# seal (top-right, fixed small box)
sx, sy, ss = 920, 100, 110
d.rectangle([sx, sy, sx+ss, sy+ss], outline=RED, width=5)
sd = ImageDraw.Draw(img)
sd.text((sx+16, sy+28), "玄", font=F(KAI, 38), fill=RED)
sd.text((sx+64, sy+28), "甲", font=F(KAI, 38), fill=RED)
sd.text((sx+16, sy+72), "門", font=F(KAI, 38), fill=RED)
sd.text((sx+64, sy+72), "印", font=F(KAI, 38), fill=RED)

# title (auto-fit, validated)
title_font, _ = pc.fit_font("玄甲门", W - 2*MARGIN, int(H*0.10), HEI, start_size=220)
pc.draw_centered(d, W, H, 540, L["title_y"], "玄甲门", title_font, GOLD_BR,
                 margin=MARGIN, stroke=5, sfill=GOLD_DK)

# pinyin
sub_font, _ = pc.fit_font("XUAN JIA MEN", W - 2*MARGIN, int(H*0.05), MONO, start_size=40)
pc.draw_centered(d, W, H, 540, L["subtitle_y"], "XUAN JIA MEN", sub_font, BONE_DIM, margin=MARGIN)

# 门规八字
gap = 240; startx = 540 - gap*1.5
for i, r in enumerate(["明辨", "守界", "执证", "复盘"]):
    f, _ = pc.fit_font(r, gap - 20, int(H*0.06), KAI, start_size=70)
    pc.draw_centered(d, W, H, startx + i*gap, L["rules_y"], r, f, GOLD_BR, margin=MARGIN)

# separator
d.line([(120, L["sep1_y"]), (960, L["sep1_y"])], fill=GOLD_DK, width=2)

# 甲壳四杰
lines = [("掌门","龙虾","玄甲之谋"),("首席","螃蟹","金甲之锋"),
         ("二师兄","明虾","复核护法"),("三师弟","寄居蟹","外援剑修")]
col_x = [250, 460, 730, 900]
for i, (role, name, desc) in enumerate(lines):
    nf, _ = pc.fit_font(name, 210, int(H*0.04), HEI, start_size=60)
    rf, _ = pc.fit_font(role, 210, int(H*0.03), KAI, start_size=50)
    df, _ = pc.fit_font(desc, 210, int(H*0.03), KAI, start_size=50)
    pc.draw_centered(d, W, H, col_x[i], L["roster_name_y"], name, nf, BONE, margin=MARGIN)
    pc.draw_centered(d, W, H, col_x[i], L["roster_role_y"], role, rf, GOLD, margin=MARGIN)
    pc.draw_centered(d, W, H, col_x[i], L["roster_desc_y"], desc, df, BONE_DIM, margin=MARGIN)

# footer
d.line([(120, L["sep2_y"]), (960, L["sep2_y"])], fill=GOLD_DK, width=2)
enf, _ = pc.fit_font("THE ARMORED ORDER OF THE CRYPTIC SHELL", W - 2*MARGIN, int(H*0.04), MONO, start_size=40)
pc.draw_centered(d, W, H, 540, L["footer_en_y"], "THE ARMORED ORDER OF THE CRYPTIC SHELL", enf, BONE_DIM, margin=MARGIN)
cnf, _ = pc.fit_font("明辨 · 守界 · 执证 · 复盘", W - 2*MARGIN, int(H*0.05), KAI, start_size=60)
pc.draw_centered(d, W, H, 540, L["footer_cn_y"], "明辨 · 守界 · 执证 · 复盘", cnf, GOLD_BR, margin=MARGIN)

# paper grain
noise = Image.effect_noise((W//3, H//3), 14).convert("L").resize((W, H))
grain = Image.new("RGB", (W, H), (0, 0, 0)); gi = grain.load(); ni = noise.load()
for yy in range(0, H, 2):
    for xx in range(0, W, 2):
        v = ni[xx, yy]; a = int(abs(v-128)/128*10)
        gi[xx, yy] = (235, 225, 200) if a > 4 else (0, 0, 0)
img = Image.blend(img, grain, 0.06)

OUT = "D:/_outbox/xuanjiamen_poster/cinematic"
os.makedirs(OUT, exist_ok=True)
png = os.path.join(OUT, "xuanjiamen_cinematic_v2.png")
pdf = os.path.join(OUT, "xuanjiamen_cinematic_v2.pdf")
img.save(png, "PNG")
pc.render_pdf(img, pdf)
print("OK validated poster ->", png, "|", pdf)
