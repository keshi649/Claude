"""听音效像不像：用 CLAP 给一段声音和一串英文标签比相似度，看排在前面的是不是想要的。自己听不见，合成的音效靠它当耳朵。
模型 laion/clap-htsat-unfused（590 MB，Apache-2.0），只用来检查，不进成片。第一次先下载：
  D=/home/user/gen/models/clap; mkdir -p $D; for f in config.json merges.txt preprocessor_config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.json pytorch_model.bin; do
    curl -sS -L -o $D/$f "https://modelscope.cn/api/v1/models/laion/clap-htsat-unfused/repo?Revision=master&FilePath=$f"; done
要 torch、transformers、soundfile、numpy。
用法：python 工具/sound_label.py 声音.wav [起:止[:名字] …]        不写时间就每 2 秒一段
  另加标签：LABELS="a wooden block hitting a table;paper tearing" python 工具/sound_label.py …
怎么看：想要的标签排第一、占 0.3 以上就算像；只喂音效那一轨（不带配乐）才准。鼓和爆炸常常分不开，烟花会被听成爆炸，这两种不用纠结。"""
import os
import sys

import numpy as np
import soundfile as sf
import torch
from transformers import ClapConfig, ClapModel, ClapProcessor

D = os.environ.get('CLAP', '/home/user/gen/models/clap'); torch.set_num_threads(4)
m = ClapModel(ClapConfig.from_pretrained(D)).eval()
m.load_state_dict(torch.load(D + '/pytorch_model.bin', map_location='cpu', weights_only=True)); p = ClapProcessor.from_pretrained(D)
L = ['a large bronze bell ringing', 'a big drum hit', 'a gong crash', 'cymbals clash', 'a fast whoosh', 'water splash', 'an ocean wave', 'fireworks exploding',
     'a crowd cheering', 'glass or ceramic breaking', 'fire crackling', 'galloping footsteps', 'a monster roaring', 'sparks sizzling', 'hammering on wood', 'explosion',
     'rocks falling', 'wind blowing', 'static noise', 'small bells chiming', 'bubbles', 'Chinese opera percussion', 'an arrow hitting wood', 'a rolling wooden wheel',
     'a person singing', 'a man speaking', 'instrumental music'] + [x.strip() for x in os.environ.get('LABELS', '').split(';') if x.strip()]
unit = lambda o: (lambda v: v / v.norm(dim=-1, keepdim=True))(getattr(o, 'pooler_output', o))
x, sr = sf.read(sys.argv[1]); x = x.mean(1) if x.ndim > 1 else x
if sr != 48000: from scipy.signal import resample_poly; x = resample_poly(x, 48000, sr); sr = 48000
S = [(float(q[0]), float(q[1]), q[2] if len(q) > 2 else '') for q in (a.split(':') for a in sys.argv[2:])] or [(a, a + 2, '') for a in np.arange(0, len(x) / sr - .3, 2)]
with torch.no_grad():
    t = unit(m.get_text_features(**p(text=L, return_tensors='pt', padding=True))); sc = m.logit_scale_a.exp().item()
    for a, b, n in S:
        w = np.pad(x[int(a * sr):int(b * sr)], (0, int(.3 * sr))).astype('float32')
        q = (sc * unit(m.get_audio_features(**p(audio=[w], sampling_rate=sr, return_tensors='pt'))) @ t.T).softmax(-1)[0].numpy()
        print(f'{a:6.2f}~{b:5.2f} {n:8s}', ' / '.join(f'{L[i]} {q[i]:.2f}' for i in np.argsort(-q)[:4]))
