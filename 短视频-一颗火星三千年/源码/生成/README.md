# 重新出图、出配乐

平时不用跑这些：成品贴图在 `../图/`，配乐在 `../audio/配乐/`。要改某一张图、换一条配乐时才用。

1. 建目录和环境（约 28 GB 磁盘；4 核 CPU、16 GB 内存够用，不要显卡）：

   ```bash
   mkdir -p /home/user/gen/{models,out,mus,emb,queue/done} && cp -r gen_img.py gen_music.py runq.sh work /home/user/gen/ && cd /home/user/gen
   uv venv -p 3.12 venv && uv pip install --python venv/bin/python --index-url https://download.pytorch.org/whl/cpu torch torchvision torchaudio
   uv pip install --python venv/bin/python "diffusers @ git+https://github.com/huggingface/diffusers@64e6f041ea6a5927fe0ad9655cdbd189585af8c8" transformers accelerate safetensors sentencepiece ftfy numpy scipy pillow opencv-python-headless huggingface_hub einops soundfile librosa modelscope fonttools brotli
   ```

   这次用的版本：torch 2.16.0（CPU）、transformers 5.27.1、diffusers 0.44.0.dev0（`Flux2KleinPipeline`、`AceStepPipeline` 当时只在开发版里有）。CPU 要支持 AMX / avx512_bf16，用 bf16 才有这个速度。

2. 模型：
   - FLUX.2-klein-4B（15 GB，Apache-2.0）从 Hugging Face 下：`venv/bin/python -c "from huggingface_hub import snapshot_download as d; d('black-forest-labs/FLUX.2-klein-4B', local_dir='models/klein4b', ignore_patterns=['flux-2-klein-4b.safetensors','*.png','*.jpg','*.webp'])"`
   - ACE-Step 1.5 XL turbo（11 GB，MIT）和 Depth Anything V2 Small（95 MB，Apache-2.0）：第一个大模型下完以后 Hugging Face 就开始限流，改从 ModelScope 下：`venv/bin/python -c "from modelscope import snapshot_download as d; d('ACE-Step/acestep-v15-xl-turbo-diffusers', local_dir='models/acestep'); d('depth-anything/Depth-Anything-V2-Small-hf', local_dir='models/depth_s', ignore_file_pattern=[r'.*\.onnx', r'.*\.pth'])"`
3. 出图：把 `图像任务.json` 里要重出的几条存成 `queue/名字.json`，`./runq.sh`；或直接 `venv/bin/python gen_img.py 任务.json`。1920×1088 一张约 4 分钟，同一个提示词的编码会存下来，换种子重出不用再编码。
   - 带 `refs` 的要先把参考图放好：`work/ref_horn_s.png`（小怪的样子，`参考/` 里有），其余几张是从前一版图里裁出来再标好的，也在 `参考/`（转成 png）。
4. 整理成贴图：`prep*.py`（抹假字、拼浮雕、量眼睛、去掉画死的烟花）、`key.py` / `key_fix.py`（抠零件）、`depth.py`（深度图）。这些脚本里写死了坐标，换了种子就要重新量。
   最后压成 WebP 再放进 `../图/`（39 张从 34 MB 压到 12 MB，画面看不出差别）：Pillow 的 `save(…, quality=90, method=5, alpha_quality=100, exact=True)`；`_d`（深度）、`_w`（眼白）两种不能有损，留 PNG。文件名在 `../js/timeline.js` 里。
5. 出配乐：`venv/bin/python gen_music.py 配乐任务.json`，52 秒一条约 80 秒。换了配乐要重新量第一拍的位置，改 `../audio/mix.py` 里的 `at`。
