# 《千万种圆，不如团圆》

27 秒的横屏短片（1920×1080，24 帧/秒）。37 个镜头，每个镜头里都有同一个圆：月亮、灯笼、鼓面、青花盘、铜镜、玉璧、藻井、汤圆……镜头一直切，圆一直不动。最后一镜，圆是一扇亮着灯的月洞门，有人拖着箱子走进去。

没有旁白，靠画面、配乐和八个字讲完：千万种圆，不如团圆。

| 文件 | 是什么 |
|---|---|
| `千万种圆不如团圆.mp4` | 成片（完整版） |
| `封面.jpg` | 封面，标题在正中，竖屏 3:4 裁切也完整 |
| `发布文案.txt` | 标题、正文、话题、置顶评论、片中的字、发布提醒 |
| `分镜.md` | 37 镜的时间、画面、字、声音 |
| `源码/` | 全部源码 |

画面全部由程序生成：Blender（Cycles）建模渲染，加上自己写的调色和合成；配乐和音效是自己写的合成器做的原创。发布时请勾选“AI 生成”。

## 片子里的真文物

七样东西的花纹用的是博物馆公开的馆藏照片（CC0，可以自由使用），贴到自己建的模型上：

| 用在 | 是什么 | 年代 | 馆藏 | 出处 |
|---|---|---|---|---|
| 第 5 镜，盘子 | 鱼藻纹青花盘 | 元，14 世纪中叶 | 大都会艺术博物馆 | [Plate with fish](https://www.metmuseum.org/art/collection/search/39638) |
| 第 6 镜，铜镜 | 金银平脱鸾鸟花蝶镜 | 唐，8 世纪 | 克利夫兰艺术博物馆 | [Mirror with Phoenixes, Birds, Butterflies, and Floral Sprays](https://clevelandart.org/art/1973.74) |
| 第 7 镜，玉璧 | 谷纹玉璧 | 战国，公元前 475–前 221 年 | 克利夫兰艺术博物馆 | [Ceremonial Disk with Grain Pattern (Bi)](https://clevelandart.org/art/1952.567) |
| 第 8 镜，漆盘 | 剔红牡丹盘 | 元末明初，14 世纪末–15 世纪初 | 克利夫兰艺术博物馆 | [Plate with Peony Decoration](https://clevelandart.org/art/1977.6) |
| 第 10 镜，绣绷 | 绣片（团花） | 清，19 世纪 | 大都会艺术博物馆 | [Medallion](https://www.metmuseum.org/art/collection/search/70251) |
| 第 11 镜，瓦当 | 龙纹瓦当 | 馆方网页未写年代 | 大都会艺术博物馆 | [Roof-tile end with dragon](https://www.metmuseum.org/art/collection/search/49228) |
| 第 13 镜，团扇 | 《周敦颐爱莲》团扇 | 清末，19 世纪末 | 大都会艺术博物馆 | [Zhou Dunyi admiring lotus flowers](https://www.metmuseum.org/art/collection/search/36172) |

绣片原件中间有一道拼缝，我在图上把它补上了。其余的东西（铜钱、建盏、月饼、灯笼、鼓、土楼、祈年殿、藻井……）都是自己建的模型，参照实物的样子，但不是某一件具体的文物。铜钱是民间花钱的样式，字是“吉祥如意”，不是哪一朝的真钱。

## 重新做一遍

```bash
# 1. 装工具
apt-get update && apt-get install -y ffmpeg fluidsynth fluid-soundfont-gm
python3.13 -m venv bpyenv && bpyenv/bin/pip install numpy scipy pillow opencv-python-headless bpy==5.3.1     # 渲染用，bpy 5.3.1 要 Python 3.13
python3 -m venv env && env/bin/pip install numpy scipy opencv-python-headless pillow OpenEXR numba soundfile librosa     # 合成、配乐用
export BPY=$PWD/bpyenv/bin/python PY=$PWD/env/bin/python

# 2. 下素材（约 660 MB，会核对校验和），摆正文物照片，画自制贴图
$PY 源码/取素材.py

# 3. 渲染。4 核没有显卡，看机器快慢要两到四个小时；断了重跑就接着来
bash 源码/渲染.sh

# 4. 配乐、合成、封面
$PY 源码/score.py score.wav
$PY 源码/comp.py --out 千万种圆不如团圆.mp4 --audio score.wav
$PY 源码/封面.py
```

这套步骤在全新目录里试过：117 个文件全部下到、校验通过，35 个三维场景和 4 个二维画面都能搭起来，没有缺文件。

只看一个镜头：`$BPY 源码/run.py --f 0,12 --scale .4 --spp 8 lantern`，再 `$PY 源码/comp.py --still 目录 --g lantern:12`。

| 源码 | 做什么 |
|---|---|
| `timeline.py` | 唯一的时间表，画面、配乐、字都读它 |
| `lib.py` | 锁圆机位、材质、灯光、常用形状 |
| `sc_a.py` … `sc_h.py`、`sc2d.py`、`people.py` | 各个镜头和人物 |
| `run.py`、`渲染.sh` | 渲染 |
| `look.py`、`grades.py`、`comp.py` | 冲印、逐镜头调色、合成、出片 |
| `inst.py`、`score.py` | 乐器和音效、谱子 |
| `texgen.py`、`rectify.py` | 自制贴图、摆正文物照片 |
| `素材.json`、`取素材.py` | 素材清单和下载 |
| `分镜表.py`、`封面.py` | 生成分镜表和封面 |

## 用到的素材

- 贴图和环境光：[Poly Haven](https://polyhaven.com)，CC0。贴图 18 种（bamboo_veneer、cobblestone_floor_08、crepe_satin、dark_wood、granite_tile、grey_stone_path、kitchen_wood、large_grey_tiles、marble_01、old_planks_02、rosewood_veneer1、rough_linen、rusty_metal_02、slate_floor、stone_tiles_02、white_plaster_02、wood_table_worn、worn_plaster_wall），环境光 9 张（brown_photostudio_02、chinese_garden、kloppenheim_02_puresky、lythwood_room、old_room、qwantani_dusk_2_puresky、snowy_forest、studio_kominka_02、studio_small_09）。
- 月面：NASA 的 [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720)；地球：NASA 的 Blue Marble 和 Black Marble。都是公有领域。
- 手的模型：Blender Studio 的 Human Base Meshes，CC0。
- 字体：思源宋体、马善政楷书，SIL OFL 1.1。
- 配乐里的部分采样：FluidR3 GM 音色库，MIT。旋律、编曲、音效都是自己写的。
