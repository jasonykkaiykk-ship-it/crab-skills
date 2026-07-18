#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 玄甲门国风海报基图生成 —— 本地 RTX 4070 / Docker ComfyUI @8188。
底模换为国风 SDXL 微调: xiaolxl/GuoFeng4_XL (Guofeng4.2XL.safetensors, cc-by-nc-sa-4.0)。
采样器/CFG 按作者 README 推荐: DPM++ 2M SDE Karras, CFG 8。
"""
import json, urllib.request, urllib.parse, urllib.error, time, sys, os

COMFY = "http://127.0.0.1:8188"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "gpu_base_v6.png")

POS = (
    "guofeng, chinese traditional painting, ink wash, wuxia martial arts movie poster, "
    "epic ancient chinese fortress gate on a misty mountain peak at night, "
    "a glowing full moon behind layered ink mountains, drifting cloud sea, "
    "a lone warrior in ornate black-and-gold ancient armor standing on the cliff, "
    "flowing cape, a solitary pine, golden dust motes, volumetric moonlight, "
    "deep ink blacks with warm gold rim light, strong chiaroscuro, "
    "traditional chinese mythology mood, masterpiece, best quality, highly detailed, "
    "no text, no letters, no words, no watermark, no signature"
)
NEG = (
    "text, words, letters, logo, watermark, signature, caption, blurry, low quality, lowres, "
    "deformed, extra limbs, extra fingers, modern buildings, neon, cars, people with visible faces, "
    "flat color, cartoon, anime, 3d render, western armor"
)

WORKFLOW = {
    "3": {"class_type": "CheckpointLoaderSimple",
          "inputs": {"ckpt_name": "Guofeng4.2XL.safetensors"}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": POS, "clip": ["3", 1]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["3", 1]}},
    "5": {"class_type": "EmptyLatentImage",
          "inputs": {"width": 1024, "height": 1536, "batch_size": 1}},
    "10": {"class_type": "KSampler",
           "inputs": {"seed": 20260718, "steps": 36, "cfg": 8.0,
                      "sampler_name": "dpmpp_2m_sde", "scheduler": "karras", "denoise": 1.0,
                      "model": ["3", 0], "positive": ["6", 0], "negative": ["7", 0],
                      "latent_image": ["5", 0]}},
    "9": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 2]}},
    "8": {"class_type": "SaveImage",
          "inputs": {"images": ["9", 0], "filename_prefix": "xuanjiamen_v6"}},
}


def post_prompt(wf):
    req = urllib.request.Request(
        f"{COMFY}/prompt",
        data=json.dumps({"prompt": wf}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["prompt_id"]


def get_history(pid):
    with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
        return json.loads(r.read())


def download_image(fname, subfolder, ftype):
    url = (f"{COMFY}/view?filename={urllib.parse.quote(fname)}"
           f"&subfolder={urllib.parse.quote(subfolder)}&type={urllib.parse.quote(ftype)}")
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def main():
    print("[*] submitting GuoFeng4.2XL txt2img to ComfyUI (GPU) ...")
    pid = post_prompt(WORKFLOW)
    print(f"[*] prompt_id = {pid}; waiting for GPU render ...")
    for i in range(180):
        time.sleep(5)
        try:
            hist = get_history(pid)
        except Exception:
            continue
        if pid in hist:
            outs = hist[pid]["outputs"]
            for node in outs.values():
                if "images" in node:
                    img = node["images"][0]
                    data = download_image(img["filename"], img.get("subfolder", ""), img.get("type", "output"))
                    with open(OUT, "wb") as f:
                        f.write(data)
                    print(f"[+] saved base image -> {OUT} ({len(data)} bytes)")
                    return
        if i % 6 == 0:
            print(f"    ... {i*5}s elapsed")
    print("[!] timeout waiting for render")
    sys.exit(1)


if __name__ == "__main__":
    main()
