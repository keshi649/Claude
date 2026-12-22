"""ACE-Step 1.5 XL turbo 出配乐（CPU）。python gen_music.py jobs.json
jobs: [{name, prompt, lyrics, dur, bpm, key, seed}] → mus/<name>.wav
先等出图的进程让出内存。"""
import sys, json, os, time, subprocess, torch
def busy(): return "gen_img.py" in subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.replace("grep", "")
t = time.time()
while any(l.startswith("venv/bin/python gen_img") for l in subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()): time.sleep(1)
print(f"waited {time.time()-t:.0f}s", flush=True)
torch.set_num_threads(4); torch.set_grad_enabled(False)
import soundfile as sf
from diffusers import AceStepPipeline
os.makedirs("mus", exist_ok=True); t = time.time()
pipe = AceStepPipeline.from_pretrained("models/acestep", torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
pipe.vae.to(torch.float32)
print(f"loaded {time.time()-t:.0f}s", flush=True)
for j in json.load(open(sys.argv[1])):
    if os.path.exists(f"mus/{j['name']}.wav") and not os.environ.get("FORCE"): continue
    t = time.time()
    a = pipe(prompt=j["prompt"], lyrics=j.get("lyrics", "[Instrumental]"), audio_duration=float(j["dur"]), bpm=j.get("bpm", 120), keyscale=j.get("key", "D minor"), timesignature=j.get("ts", "4"),
             num_inference_steps=j.get("steps", 8), generator=torch.Generator().manual_seed(j.get("seed", 1)), output_type="latent").audios
    t1 = time.time(); a = pipe.vae.decode(a.transpose(1, 2).float()).sample[0].float(); a = a * (0.891 / a.abs().max().clamp(min=1e-6)); print("  解码 %.0fs" % (time.time() - t1), flush=True)
    sf.write(f"mus/{j['name']}.wav", a.float().cpu().numpy().T, 48000); print(j["name"], f"{time.time()-t:.0f}s", tuple(a.shape), flush=True)
