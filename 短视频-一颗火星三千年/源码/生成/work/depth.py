# 用法：python work/depth.py 名字 …   读 out/<名字>.png → 写 图/<名字>_d.png（近处亮）
import sys, torch, cv2, numpy as np, time
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
torch.set_num_threads(4); torch.set_grad_enabled(False)
P = "models/depth_s"; D = "/home/user/Claude/短视频-一颗火星三千年/源码/图/"
pr = AutoImageProcessor.from_pretrained(P); m = AutoModelForDepthEstimation.from_pretrained(P).eval()
for n in sys.argv[1:]:
    t = time.time(); im = Image.open(f"out/{n}.png").convert("RGB")
    x = pr(images=im, return_tensors="pt", size={"height": 518, "width": 924}); d = m(**x).predicted_depth[0].numpy()
    d = (d - d.min()) / (d.max() - d.min()); d = cv2.resize(d, (960, 544), interpolation=cv2.INTER_CUBIC); d = cv2.GaussianBlur(d, (0, 0), 2.0)
    cv2.imencode(".png", (np.clip(d, 0, 1) * 255).astype(np.uint8))[1].tofile(D + n + "_d.png"); print(n, f"{time.time()-t:.1f}s", d.shape)
