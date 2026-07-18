---
name: chinese-poster
description: Validated Chinese-style poster generation with auto-layout validation, exact font fitting, and PIL/Playwright rendering backends. Use this when creating posters in Chinese wuxia / cinematic / traditional styles that require precise typography, multi-layer scene composition (mountains/moon/warrior), and guaranteed no-overflow output.
version: 1.1.0
agent_created: true
display_name: "Chinese Poster（中文海报）"
display_name_en: "Chinese Poster"
description_zh: "验证式中文海报生成（自动排版校验+精确字号适配+PIL/Playwright双后端）"
visibility: "public"
---

# Chinese-Style Poster Skill

A validated pipeline for generating Chinese-themed posters (wuxia/cinematic/traditional)
with **zero blind iteration** — every layout decision is measured before drawing.

## Core Problem Solved

Previous canvas-design approach required 3–4 rounds of trial-and-error because:
1. Font sizes were guessed → text overflowed canvas edges
2. The model cannot see rendered images → clipping only caught after saving
3. Hardcoded font paths broke on other machines
4. reportlab dependency was missing → no PDF

This skill fixes all four with **pre-draw measurement + validation**.

## Architecture

```
chinese-poster/
├── SKILL.md                          ← this file
├── scripts/
│   ├── poster_core.py                ← reusable validated primitives
│   ├── xuanjiamen_cinematic.py       ← demo: 玄甲门 cinematic poster (PIL)
│   ├── gpu_base_gen.py               ← ★ GPU base-image generator (ComfyUI API, sd_xl_base)
│   ├── gpu_guofeng_base_gen.py       ← ★ 国风风格 Demo: GuoFeng4_XL 底模 txt2img (Style Model Swap)
│   └── xuanjiamen_v6_overlay.py      ← 玄甲门 v6 branding 叠字 (复用 poster_core, GPU底图+文字)
└── references/
    ├── xuanjiamen_branding.md        ← 玄甲门门派 Branding 准则（师承龙虾师父）
    └── workflow_sdxl_txt2img.json     ← ComfyUI SDXL txt2img workflow (loadable in UI)
```

### poster_core.py API

| Function | Purpose |
|---|---|
| `detect_chinese_fonts()` | Scan OS for kai/hei/song/mono fonts; return `{style: path}` dict. Fallback-safe across Windows/macOS/Linux |
| `fit_font(text, max_w, max_h=None, font_path=..., start_size=240, min_size=8)` | Return `(ImageFont, size)` where rendered text fits inside `max_w × max_h`. Binary-searches down from `start_size`. Exact — no guessing |
| `draw_centered(draw, canvas_w, canvas_h, cx, cy, text, font, fill, margin=20, stroke=0)` | Draw centered text **with bounds validation**. Raises `ValueError` if text would overflow margins (including stroke padding). Catches overflow BEFORE pixels are committed |
| `render_pdf(img, path, dpi=200.0)` | PIL-native PDF export. No reportlab needed |
| `cinematic_layout(H)` | Return y-anchor fractions for standard cinematic template (title at 55.5%, rules at 66.5%, etc.) |
| `vertical_gradient(img, stops)` | Vertical color gradient helper |

### Workflow (for any new poster)

```python
from poster_core import detect_chinese_fonts, fit_font, draw_centered, render_pdf, cinematic_layout

# 1. Auto-detect fonts
fonts = detect_chinese_fonts()

# 2. Render your scene (sky, mountains, characters...) into a PIL Image `img`

# 3. Downscale, create ImageDraw
img = img.resize((W, H), Image.LANCZOS)
d = ImageDraw.Draw(img)

# 4. Get layout anchors
L = cinematic_layout(H); MARGIN = 24

# 5. For each text block: fit_font → draw_centered (validated)
title_f = fit_font("你的标题", W - 2*MARGIN, int(H*0.10), fonts["hei"])
draw_centered(d, W, H, cx, L["title_y"], "你的标题", title_f, GOLD, margin=MARGIN)

# 6. Save PNG + PDF
img.save("out.png", "PNG")
render_pdf(img, "out.pdf")
```

**Key rule**: Never hardcode font size or position without fit/draw_centered. If any call raises `layout-overflow`, adjust max_w/max_h or start_size and retry once.

## Composition Templates

### Cinematic (default)
Scene occupies top ~60% of canvas; text lives in bottom ~40%. Best for movie-poster feel.
Anchors from `cinematic_layout(H)`: title(55.5%), subtitle(60.5%), rules(66.5%), roster(76–81.5%), footer(91.5–95.5%).

### Traditional (centered)
All content centered vertically. Title large at center, rules below, footer near bottom. Use for scroll/vertical-banner style.

### 门派 Branding 模板：玄甲门（师承龙虾师父）
完整准则见 `references/xuanjiamen_branding.md`。海报须严守：
- **命名三层真义**：玄=谋略(墨黑/神光) · 甲=守护(描金/铠甲) · 门=传承(门匾/印章)
- **门规八字**（视觉核心，庄重横排或四列）：明辨 · 守界 · 执证 · 复盘
- **位份不可错排**：掌门 龙虾🦞 / 首席 螃蟹🦀 / 二师兄 明虾🦐 / 三师弟 寄居蟹🐚
- **战甲旗号**：金甲（与玄甲并列，保硬壳识别度）
- **四色法度**：墨黑(体)·描金(魂)·朱砂(印)·骨色(纸)
- **师父审美终裁**：命名承载多层含义(完整>平等) / 门规即SOP(守界≈boundary·执证≈artifact·复盘≈retro) / 位份即分工(师门秩序非扁平罗列) / 硬壳味须保留(金甲战旗)

## Rendering Backends

| Backend | Quality | Speed | Dependencies |
|---|---|---|---|
| **★ GPU (ComfyUI @8188 / RTX 4070 / SDXL)** | ★★★★★ Photo-realistic (AI scene) | ~60–120s | Docker ComfyUI, `sd_xl_base_1.0` |
| **Playwright HTML/CSS** | ★★★★ Excellent (real kerning, CSS glow/blur, blend modes) | Medium (~3s) | npx playwright |
| **PIL (poster_core)** | ★★★ Good (vector text, gradients, blur) | Fast (~1s) | Pillow only |
| **nano-banana-pro base image** | ★★★★★ Photo-realistic (AI scene, cloud) | Slow (~30s) | GEMINI_API_KEY (**本机无**) |

### ★ Default Pipeline — Local GPU + HTML Overlay (Jason 2026-07-17: "use GPU, much better")

This is the **preferred** path. No external API key needed (unlike nano-banana-pro).

```
Step 1: GPU base image  →  python scripts/gpu_base_gen.py
        (ComfyUI @ http://127.0.0.1:8188, SDXL, ~60–120s on RTX 4070; writes gpu_base.png)
Step 2: Build an HTML overlay (background: url('gpu_base.png') + scrims + branding text)
Step 3: npx playwright screenshot  →  final poster PNG (crisp Chinese typography over photo-real scene)
```

- `gpu_base_gen.py` submits an SDXL txt2img workflow via `/prompt`, polls `/history`, downloads via `/view`. Edit `POS`/`NEG`/`seed`/`width`/`height` as needed.
- A loadable copy of the workflow lives at `references/workflow_sdxl_txt2img.json` (drag into ComfyUI UI).
- ComfyUI status probe: `curl.exe -s http://127.0.0.1:8188/system_stats` → confirms `cuda:0 NVIDIA GeForce RTX 4070 ...`.
- If ComfyUI is down, fall back to the Playwright HTML route with a **procedural** scene, or to PIL (`poster_core`).

### ★★ Style Model Swap — 国风/水墨 SDXL checkpoint (v6 沉淀)

要让海报带特定画风（国风 / 水墨 / 商业），**不换管线，只换底模**：

1. **选型**：挑一个**基于 SDXL 1.0 训练**的 checkpoint（须兼容 `sd_xl_base_1.0` 的 clip/vae，不要 SD1.5）。
   - 推荐：`xiaolxl/GuoFeng4_XL` → `Guofeng4.2XL.safetensors`（国风 SDXL 全量，cc-by-nc-sa-4.0，个人/门派宣传可用；作者荐 **DPM++ 2M SDE Karras / CFG 8**）。
2. **落盘**：放进 ComfyUI 的 `checkpoints/` 目录（本机 Docker = 容器内 `/workspace/models/checkpoints/`；或挂载的 host 目录）。
3. **改脚本**：把 `WORKFLOW["3"]["inputs"]["ckpt_name"]` 改成新文件名（即 `gpu_base_gen.py` / `v6_gen.py` 的 `CheckpointLoaderSimple` 节点）。采样器/CFG 跟随原作者推荐。
4. **验证被识别**：`curl.exe -s http://127.0.0.1:8188/object_info/CheckpointLoaderSimple` 返回的 ckpt 列表里应出现该文件名。
5. **叠字层不变**：底图换风格后，`poster_core` 叠字脚本（scrim + 描金 + 门规 + 四杰）完全复用。

> 完整可跑样例：`D:/_outbox/xuanjiamen_poster/v6/v6_gen.py`（国风底模版）+ `v6_overlay.py`（玄甲门 branding 叠字）。

**⚠️ HuggingFace 下载坑（必记）**：`huggingface_hub` 默认走 **xet** 分块传输，在受限网络下会**握手挂死**（1 分钟仅 256KB、无进度）。解决：
- 下载时加环境变量 **`HF_HUB_DISABLE_XET=1`**，强制走纯 HTTPS 分片（实测 30s 达 61MB，恢复正常速率）。
- 或宿主侧 `curl -L "https://huggingface.co/<repo>/resolve/main/<file>"` 直下（CDN 200 可达），再 `docker cp` 进容器（若宿主沙箱拦大文件则改容器内下载）。
- **断点续传**：`huggingface_hub` 用 `.cache/huggingface/download/*.incomplete` 续传，重跑同一命令即可，**勿删缓存**。

### Alternate: nano-banana-pro (cloud, needs key)

If a `GEMINI_API_KEY` becomes available, substitute Step 1 above with nano-banana-pro for
higher-fidelity / stylized base images (e.g. warm-paper 师父-style). Same overlay steps 2–3.

### Playwright HTML/CSS Route (also used for overlay)

For maximum visual fidelity (real CSS `text-shadow`, `backdrop-filter`, `linear-gradient`, blend modes):

1. Generate an `.html` file with inline CSS styling the full poster (use `gpu_base.png` as `background-image`)
2. Use `npx playwright@1.59.1 screenshot --viewport-size=1080,1620` to capture it as PNG
3. Add `top/bottom scrim` gradients so overlaid text stays legible against the busy GPU scene

See `playwright-browser-automation` skill for browser automation details.

## Color Palettes (built-in reference)

| Palette | Colors | Vibe |
|---|---|---|
| **墨铠 (Ink-Armor)** | Ink-black, bone-warm, gold-bronze, vermilion-red | Classic wuxia |
| **青锋 (Azure Blade)** | Deep navy, ice-blue, silver-white, jade-green | Sword-school |
| **朱砂 (Vermilion Seal)** | Crimson-red, warm-gold, parchment-white, ink-black | Imperial |

## Pitfalls Avoided

- ❌ Text overflowing canvas edges → ✅ `draw_centered` raises before drawing
- ❌ Wrong font path on different machines → ✅ `detect_chinese_fonts` scans automatically  
- ❌ reportlab not installed → ✅ `render_pdf` uses PIL native writer
- ❌ 3+ rounds of blind iteration → ✅ `fit_font` measures exactly
- ❌ AI model can't see its own output → ✅ Validation catches errors programmatically
- ❌ HF `huggingface_hub` 默认 xet 传输握手挂死（大文件卡 256KB）→ ✅ `HF_HUB_DISABLE_XET=1` 走纯 HTTPS 分片（详见「Style Model Swap」）

## Demo

**GPU route (recommended):**
```bash
python scripts/gpu_base_gen.py          # → gpu_base.png (RTX 4070, ~60–120s)
# then open xuanjiamen_v5.html in Playwright and screenshot
```

**PIL route (CPU fallback):**
```bash
python scripts/xuanjiamen_cinematic.py
```
Outputs: `xuanjiamen_cinematic_v2.png` + `_v2.pdf` in `D:/_outbox/xuanjiamen_poster/cinematic/`.
