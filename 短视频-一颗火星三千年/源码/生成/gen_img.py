"""FLUX.2-klein-4B 批量出图（CPU / AMX bf16）。
用法：python gen_img.py jobs.json
jobs: [{name, prompt, refs:[path...], w, h, seed, steps}]；输出 out/<name>.png
先只加载文本编码器把提示词编码好存盘，再释放、加载主模型，15 GB 内存够用。"""
import sys, json, os, time, hashlib, gc, torch
from PIL import Image
torch.set_num_threads(4); torch.set_grad_enabled(False)
from diffusers import Flux2KleinPipeline
M = "models/klein4b"
jobs = json.load(open(sys.argv[1]))
OUT = os.environ.get("OUT", "out"); os.makedirs(OUT, exist_ok=True)
jobs = [j for j in jobs if os.environ.get("FORCE") or not os.path.exists(f"{OUT}/{j['name']}.png")]
key = lambda p: "emb/k_" + hashlib.sha1(p.encode()).hexdigest()[:16] + ".pt"
need = sorted({j["prompt"] for j in jobs if not os.path.exists(key(j["prompt"]))})
t0 = time.time()
if need:
    pipe = Flux2KleinPipeline.from_pretrained(M, transformer=None, vae=None, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
    print(f"text encoder loaded {time.time()-t0:.1f}s", flush=True)
    for p in need:
        e, _ = pipe.encode_prompt(prompt=p, device="cpu"); torch.save(e.clone(), key(p))
    print(f"encoded {len(need)} prompts {time.time()-t0:.1f}s", flush=True)
    del pipe; gc.collect()
if jobs:
    pipe = Flux2KleinPipeline.from_pretrained(M, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
    pipe.vae.to(torch.float32) if os.environ.get("VAE32") else None
    pipe.set_progress_bar_config(disable=True)
    print(f"transformer loaded {time.time()-t0:.1f}s", flush=True)
    for j in jobs:
        t = time.time()
        refs = [Image.open(r).convert("RGB") for r in j.get("refs", [])] or None
        im = pipe(image=refs, prompt_embeds=torch.load(key(j["prompt"])), width=j.get("w", 1024), height=j.get("h", 576),
                  num_inference_steps=j.get("steps", 4), guidance_scale=1.0,
                  generator=torch.Generator().manual_seed(j.get("seed", 1))).images[0]
        im.save(f"{OUT}/{j['name']}.png")
        print(f"{j['name']} {time.time()-t:.1f}s", flush=True)
print(f"all done {time.time()-t0:.1f}s")
