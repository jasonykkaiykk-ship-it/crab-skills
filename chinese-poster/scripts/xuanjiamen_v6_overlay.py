#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 玄甲门国风海报 —— 在 GPU 基图上叠加门派 branding。
遵循 references/xuanjiamen_branding.md 构图律：
  - 底部墨黑渐隐 scrim 保证文字可读
  - 描金门派名居中、门规八字列下
  - 朱砂印章落右上角
  - 四杰位份成列、中英页脚
复用 chinese-poster 技能的 poster_core (字体检测/自适应/校验)。
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "gpu_base_v6.png")
OUT_PNG = os.path.join(HERE, "xuanjiamen_v6.png")
OUT_PDF = os.path.join(HERE, "xuanjiamen_v6.pdf")

sys.path.insert(0, r"C:/Users/jason/.workbuddy/skills/chinese-poster/scripts")
from poster_core import detect_chinese_fonts, fit_font, draw_centered, render_pdf

# 四色法度
INK   = (17, 17, 17)        # 墨黑
GOLD  = (214, 178, 86)      # 描金
GOLD_HI = (240, 210, 140)   # 描金高光
CINNA = (193, 48, 40)       # 朱砂
BONE  = (230, 222, 205)     # 骨色


def add_scrim(img):
    """底部墨黑渐隐 scrim，提升文字可读性。"""
    W, H = img.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    y0 = int(H * 0.50)
    for y in range(y0, H):
        t = (y - y0) / (H - y0)
        a = int(40 + 200 * (t ** 1.4))   # 顶部淡，底部浓
        d.line([(0, y), (W, y)], fill=(INK[0], INK[1], INK[2], a))
    base = img.convert("RGBA")
    return Image.alpha_composite(base, overlay).convert("RGB")


def draw_centered_safe(draw, W, H, cx, cy, text, font, fill, margin=20, stroke=0, sfill=None):
    """draw_centered 但溢出时降字号重试，不崩。"""
    from poster_core import draw_centered as dc
    try:
        dc(draw, W, H, cx, cy, text, font, fill, margin, stroke, sfill)
    except ValueError:
        f2, _ = fit_font(text, int(W * 0.92), font_path=font.path, start_size=font.size - 8)
        dc(draw, W, H, cx, cy, text, f2, fill, margin, stroke, sfill)


def centered(draw, W, cy, text, font, fill, stroke=0, sfill=None):
    bb = draw.textbbox((0, 0), text, font=font)
    w = bb[2] - bb[0]
    x = W / 2 - w / 2 - bb[0]
    y = cy - (bb[3] - bb[1]) / 2 - bb[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill or fill)


def main():
    if not os.path.exists(BASE):
        print(f"[!] base not found: {BASE}\n    run v6_gen.py first.")
        sys.exit(1)
    img = Image.open(BASE).convert("RGB")
    W, H = img.size
    print(f"[*] base {W}x{H}")

    img = add_scrim(img)
    draw = ImageDraw.Draw(img)
    fonts = detect_chinese_fonts()
    print("[*] fonts:", {k: (os.path.basename(v) if v else None) for k, v in fonts.items()})
    hei = fonts["hei"]; kai = fonts["kai"] or fonts["hei"]; song = fonts["song"] or fonts["hei"]

    # --- 朱砂印章 (右上角) ---
    seal_s = 132
    sx0, sy0 = W - seal_s - 70, 64
    draw.rounded_rectangle([sx0, sy0, sx0 + seal_s, sy0 + seal_s], radius=10,
                           fill=CINNA, outline=GOLD_HI, width=3)
    draw.rectangle([sx0 + 12, sy0 + 12, sx0 + seal_s - 12, sy0 + seal_s - 12],
                   outline=(240, 200, 150), width=1)
    sf, _ = fit_font("玄", seal_s - 30, font_path=kai, start_size=seal_s - 30)
    centered(draw, W, sy0 + seal_s / 2, "玄", sf, BONE)

    # --- 门派名 (描金, 黑体, 大) ---
    tf, _ = fit_font("玄甲门", int(W * 0.9), font_path=hei, start_size=280)
    draw_centered_safe(draw, W, H, W / 2, H * 0.600, "玄甲门", tf, GOLD,
                       margin=24, stroke=4, sfill=INK)

    # --- 副标 (金甲战旗 · XUANJIA MEN) ---
    subf, _ = fit_font("金甲战旗 · XUANJIA MEN  THE ARMORED ORDER", int(W * 0.88),
                       font_path=hei, start_size=46)
    centered(draw, W, H * 0.662, "金甲战旗 · XUANJIA MEN  THE ARMORED ORDER", subf, GOLD_HI)

    # --- 门规八字 (楷体, 描金) ---
    rf, _ = fit_font("明辨 · 守界 · 执证 · 复盘", int(W * 0.9), font_path=kai, start_size=92)
    centered(draw, W, H * 0.728, "明辨 · 守界 · 执证 · 复盘", rf, GOLD)

    # --- 分隔金线 ---
    ly = int(H * 0.778)
    draw.line([(W * 0.30, ly), (W * 0.70, ly)], fill=GOLD, width=2)

    # --- 四杰位份 (紧凑一列) ---
    roster = "掌门·龙虾    首席·螃蟹    二师兄·明虾    三师弟·寄居蟹"
    rf2, _ = fit_font(roster, int(W * 0.92), font_path=hei, start_size=40)
    centered(draw, W, H * 0.818, roster, rf2, BONE)

    # --- 页脚 (中英) ---
    ef, _ = fit_font("XUANJIA MEN  ·  THE ARMORED ORDER", int(W * 0.9),
                     font_path=song, start_size=34)
    centered(draw, W, H * 0.882, "XUANJIA MEN  ·  THE ARMORED ORDER", ef, GOLD_HI)
    cf, _ = fit_font("玄甲之谋 · 金甲之锋", int(W * 0.9), font_path=kai, start_size=38)
    centered(draw, W, H * 0.922, "玄甲之谋 · 金甲之锋", cf, BONE)

    img.save(OUT_PNG)
    render_pdf(img, OUT_PDF)
    print(f"[+] v6 poster -> {OUT_PNG}")
    print(f"[+] v6 pdf    -> {OUT_PDF}")


if __name__ == "__main__":
    main()
