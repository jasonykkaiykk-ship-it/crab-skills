#!/usr/bin/env python3
"""Generate 玄甲门 wuxia base image on local RTX 4070 via Docker ComfyUI @8188."""
import json, urllib.request, urllib.error, time, sys, os

COMFY = "http://127.0.0.1:8188"
OUT = r"D:/_outbox/xuanjiamen_poster/cinematic/gpu_base.png"

POS = (
    "masterpiece, best quality, photorealistic, cinematic wuxia martial arts poster background, "
    "ink wash painting aesthetic fused with photography, dramatic dark night sky with a glowing full moon, "
    "volumetric moonlight god rays, layered misty mountains receding into atmospheric fog, "
    "silhouette of a lone warrior in ornate ancient armor standing on a cliff edge, flowing cape, "
    "a solitary pine tree on the cliff, golden dust motes drifting in the air, "
    "deep blacks with warm gold rim light, strong chiaroscuro, traditional Chinese mythology mood, "
    "epic scale, highly detailed, no text, no letters, no words, no watermark, no signature"
)
NEG = (
    "text, words, letters, logo, watermark, signature, caption, blurry, low quality, lowres, "
    "deformed, extra limbs, extra fingers, modern buildings, neon, cars, people with faces, "
    "flat color, cartoon, anime, 3d render"
)

WORKFLOW = {
    "3": {"class_type": "CheckpointLoaderSimple",
          "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": POS, "clip": ["3", 1]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["3", 1]}},
    "5": {"class_type": "EmptyLatentImage",
          "inputs": {"width": 1024, "height": 1536, "batch_size": 1}},
    "10": {"class_type": "KSampler",
           "inputs": {"seed": 20260717, "steps": 32, "cfg": 7.0,
                      "sampler_name": "dpmpp_2m", "scheduler": "karras", "denoise": 1.0,
                      "model": ["3", 0], "positive": ["6", 0], "negative": ["7", 0],
                      "latent_image": ["5", 0]}},
    "9": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 2]}},
    "8": {"class_type": "SaveImage",
          "inputs": {"images": ["9", 0], "filename_prefix": "xuanjiamen_gpu"}},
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
    url = f"{COMFY}/view?filename={urllib.parse.quote(fname)}&subfolder={urllib.parse.quote(subfolder)}&type={urllib.parse.quote(ftype)}"
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

import urllib.parse

def main():
    print("[*] submitting SDXL txt2img workflow to ComfyUI (GPU) ...")
    pid = post_prompt(WORKFLOW)
    print(f"[*] prompt_id = {pid}; waiting for GPU render ...")
    for i in range(120):
        time.sleep(5)
        try:
            hist = get_history(pid)
        except Exception as e:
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
        print(f"    ... {i*5}s elapsed")
    print("[!] timeout waiting for render")
    sys.exit(1)

if __name__ == "__main__":
    main()
