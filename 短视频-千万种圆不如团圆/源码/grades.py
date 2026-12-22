# 每个镜头的冲印参数（look.grade 的参数）；INK：字用黑的；STEAM：俯拍的热气
G = {}
INK = {}
STEAM = {
    'bowl':     dict(a=.22, seed=2, r=1.0),
    'steamer':  dict(a=.62, seed=3, r=1.25, t=30),
    'hotpot':   dict(a=.55, seed=4, r=1.15, t=10),
    'tangyuan': dict(a=.42, seed=5, r=1.05, t=50),
    'tea':      dict(a=.45, seed=6, r=1.0, t=5),
    'table':    dict(a=.42, seed=7, r=.55, t=20),
}
