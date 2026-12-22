# 按 素材.json 下载全部素材（约 660 MB）、核对 sha256，再摆正馆藏照片、画出自制贴图。已经有的跳过。
#   python 取素材.py            下载到 ./assets（或 YUAN_ASSETS 指的目录）
import os, sys, json, hashlib, zipfile, subprocess, urllib.request, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.environ.setdefault('YUAN_ASSETS', os.path.join(HERE, 'assets'))
F = [f for x in json.load(open(f'{HERE}/素材.json')) for f in x['files']]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def one(f):
    p = f"{A}/{f['path']}"
    if os.path.exists(p) and os.path.getsize(p) == f['bytes'] and sha(p) == f['sha256']: return None
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for k in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f['url'], headers={'User-Agent': 'Mozilla/5.0 (compatible; asset-fetch/1.0)'}), timeout=120).read(); open(p + '.part', 'wb').write(b); os.replace(p + '.part', p); break
        except Exception as e:
            if k == 3: return f"没下到 {f['path']}：{e!r}"[:200]
    return None if sha(p) == f['sha256'] else f"校验不一致 {f['path']}（来源可能换了新版，看一眼再用）"
with cf.ThreadPoolExecutor(8) as ex: bad = [r for r in ex.map(one, F) if r]
print(f'{len(F) - len(bad)}/{len(F)} 个文件就绪', *bad, sep='\n')
z = f'{A}/misc/hbm.zip'; d = f'{A}/misc/hbm'
if os.path.exists(z) and not os.path.isdir(d):
    with zipfile.ZipFile(z) as q: q.extract('human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend', d)
for c in ('rectify.py', 'texgen.py'): subprocess.run([sys.executable, f'{HERE}/{c}'], check=True)
sys.exit(1 if bad else 0)
