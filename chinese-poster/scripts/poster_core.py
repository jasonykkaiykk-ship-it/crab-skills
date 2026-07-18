#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
poster_core.py — validated primitives for Chinese-style poster generation.

Why this exists (lessons from blind iterative poster work):
  1. The model CANNOT see the rendered image, so overflow/clipping was only
     caught after the fact. -> We VALIDATE layout with textbbox BEFORE drawing.
  2. Guessing font sizes wasted 3+ rounds. -> fit_font() measures the real
     rendered width/height and shrinks until it fits (exact, one-shot).
  3. Hardcoded font paths broke portability. -> detect_chinese_fonts() scans
     the OS for kai/hei/song automatically.
  4. reportlab was missing. -> render_pdf() uses PIL's native PDF writer.

Only dependency: Pillow.
"""
import os
from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------------------
# 1. Auto Chinese-font detection
# ---------------------------------------------------------------------------
def detect_chinese_fonts():
    """Return {style: path} for kai/hei/song/mono, scanning common font dirs."""
    candidates = []
    roots = [
        r"C:/Windows/Fonts",
        "/System/Library/Fonts",
        "/System/Library/Fonts/Supplemental",
        "/usr/share/fonts",
        "/usr/local/share/fonts",
    ]
    for root in roots:
        if os.path.isdir(root):
            for f in os.listdir(root):
                fl = f.lower()
                if fl.endswith((".ttf", ".ttc", ".otf")):
                    candidates.append(os.path.join(root, f))

    def find(*keys):
        hits = [c for c in candidates if all(k in c.lower() for k in keys)]
        return hits[0] if hits else None

    out = {
        "hei": find("hei") or find("simhei") or find("yahei") or find("black"),
        "kai": find("kai") or find("simkai") or find("xing") or find("stkaiti"),
        "song": find("song") or find("simsun") or find("stsong"),
        "mono": find("mono") or find("consola") or find("menlo") or find("arial"),
    }
    # last-resort fallback
    if not out["hei"] and candidates:
        out["hei"] = candidates[0]
    if not out["mono"] and candidates:
        out["mono"] = candidates[-1]
    return out


# ---------------------------------------------------------------------------
# 2. Exact font fitting (shrinks until text <= max_w AND max_h)
# ---------------------------------------------------------------------------
def _measure(text, font):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    bb = d.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1]


def fit_font(text, max_w, max_h=None, font_path=None, start_size=240, min_size=8):
    """Return (ImageFont, size) so rendered text width <= max_w (and height<=max_h)."""
    size = start_size
    while size > min_size:
        f = ImageFont.truetype(font_path, size)
        w, h = _measure(text, f)
        ok = w <= max_w and (max_h is None or h <= max_h)
        if ok:
            return f, size
        size -= 2
    return ImageFont.truetype(font_path, min_size), min_size


# ---------------------------------------------------------------------------
# 3. Bounds-validated centered text (raises on overflow -> no blind shipping)
# ---------------------------------------------------------------------------
def draw_centered(draw, canvas_w, canvas_h, cx, cy, text, font, fill,
                  margin=20, stroke=0, sfill=None):
    bb = draw.textbbox((0, 0), text, font=font)
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    x = cx - w / 2 - bb[0]
    y = cy - h / 2 - bb[1]
    pad = stroke
    if (x - pad < margin or y - pad < margin or
            x + w + pad > canvas_w - margin or y + h + pad > canvas_h - margin):
        raise ValueError(
            f"[layout-overflow] '{text}' box=({x:.0f},{y:.0f},{x + w:.0f},{y + h:.0f}) "
            f"canvas=({canvas_w},{canvas_h}) margin={margin}"
        )
    draw.text((x, y), text, font=font, fill=fill,
              stroke_width=stroke, stroke_fill=sfill or fill)


# ---------------------------------------------------------------------------
# 4. PIL-native PDF (no reportlab needed)
# ---------------------------------------------------------------------------
def render_pdf(img, path, dpi=200.0):
    img.convert("RGB").save(path, "PDF", resolution=dpi)


# ---------------------------------------------------------------------------
# 5. Composition template: cinematic (scene top ~60%, text bottom ~40%)
#    Returns vertical anchors as fractions of H for standard blocks.
# ---------------------------------------------------------------------------
def cinematic_layout(H):
    return {
        "title_y": H * 0.555,
        "subtitle_y": H * 0.605,
        "rules_y": H * 0.665,
        "sep1_y": H * 0.715,
        "roster_name_y": H * 0.760,
        "roster_role_y": H * 0.788,
        "roster_desc_y": H * 0.815,
        "sep2_y": H * 0.875,
        "footer_en_y": H * 0.915,
        "footer_cn_y": H * 0.955,
    }


# Convenience: vertical gradient sky helper
def vertical_gradient(img, stops):
    """stops = [(t0,(r,g,b)), ...] interpolated over image height."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        # find surrounding stops
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0
                r = int(c0[0] + (c1[0] - c0[0]) * f)
                g = int(c0[1] + (c1[1] - c0[1]) * f)
                b = int(c0[2] + (c1[2] - c0[2]) * f)
                d.line([(0, y), (W, y)], fill=(r, g, b))
                break
