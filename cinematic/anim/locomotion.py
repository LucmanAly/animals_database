"""python3 cinematic/anim/locomotion.py [ANIMAL] [ACTION]: walk, trot, run of each animal. Numbers and where they come from: cinematic/RESEARCH.md"""
import sys
from gaits import *
W = lambda u, n=1, off=0.: math.sin(TAU * (n * u - off))
LAT = lambda lag: dict(back_l=0., front_l=lag, back_r=.5, front_r=.5 + lag)   # lateral sequence walk: hind foot, then the fore foot of the same side
CLIPS = {}; PAR = {}
def clip(a, name, **extra):
    def deco(f): CLIPS[a, name] = (f, extra); return f
    return deco
def put(a, name, sec, stride, legs, duty, lift, centre, width, style, **extra):
    PAR[a, name] = dict(sec=sec, stride=stride, legs=legs, duty=duty, lift=lift, centre=centre, width=width); CLIPS[a, name] = (lambda sk: (sec, (fitted if style.get('fit') else gait)(sk, sec, stride, legs, duty, lift, centre, width, style)), dict(stride=stride, **extra))
fb = lambda f, b: dict(front=f, back=b)
cat = dict(fit=1, soft=1, heel=fb(.75, .85), off=.30, curl=fb(.95, .55), fold=fb(1.25, .25), give=fb(.10, .10), bob=.55, hip_yaw=.24, sh_yaw=.20, hip_roll=.055, sh_roll=.06, sway=.022, low=-.005, neck=.18, head=-.10, nod=.02, rise=.050, scap=.72, ratio=.75, hock=fb(0., -.12), push=fb(-.05, -.42))
put('lion', 'walk', 1.36, 1.36, LAT(.23), fb(.66, .66), fb(.085, .07), fb(-.07, .0), fb(.045, .035), {**cat, 'extra': lambda u: dict(tail_base=[.10, .10 * W(u, 1, .1), 0], tail_curl=[.10, .16 * W(u, 1, .3), 0], lid=.12)})
put('tiger', 'walk', 1.45, 1.42, LAT(.22), fb(.67, .66), fb(.075, .06), fb(-.06, .0), fb(.05, .04), {**cat, 'low': -.040, 'hock': fb(0., -.34), 'neck': .34, 'head': -.26, 'rise': .075, 'scap': .78, 'sh_yaw': .24, 'hip_roll': .07, 'sh_roll': .08, 'sway': .028, 'extra': lambda u: dict(tail_base=[.16, .12 * W(u, 1, .1), 0], tail_curl=[.16, .22 * W(u, 1, .3), 0], lid=.15)})
put('fox', 'walk', .80, 1.30, LAT(.22), fb(.62, .62), fb(.095, .08), fb(-.05, .05), fb(.11, .11), {**cat, 'low': .0, 'hock': fb(0., -.28), 'neck': .22, 'head': -.14, 'rise': .03, 'scap': .5, 'hip_roll': .05, 'sh_roll': .045, 'sway': .02, 'bob': .6, 'extra': lambda u: dict(tail_base=[.12, .07 * W(u, 1, .1), 0], tail_curl=[.05, .10 * W(u, 1, .3), 0])})
horse = dict(heel=fb(.62, .70), off=.22, curl=fb(.95, .85), fold=fb(1.05, .10), give=fb(.0, .0), past=fb(-.22, -.20), past_sw=fb(1.0, .9), toe_up=.10, bob=.62, hip_yaw=.14, sh_yaw=.10, hip_roll=.05, sh_roll=.03, sway=.014, low=-.022, neck=.20, head=-.12, nod=.055, nod_lag=.02, rise=.012, scap=.85, ratio=1.0, swing_out=.0, push=fb(0., -.15))
put('horse', 'walk', 1.08, 1.24, LAT(.23), fb(.62, .63), fb(.075, .065), fb(-.06, .04), fb(.03, .045), {**horse, 'extra': lambda u: dict(tail_base=[.02, .05 * W(u, 1, .1), 0], tail_curl=[0, .06 * W(u, 1, .3), 0])})
if __name__ == '__main__':
    import importlib
    sys.modules["locomotion"] = sys.modules["__main__"]
    importlib.import_module("runs"); importlib.import_module("gaits2")
    sk = {}
    for (a, n), (f, extra) in CLIPS.items():
        if a in (sys.argv[1:2] or [a]) and n in (sys.argv[2:3] or [n]): sk.setdefault(a, Skel(a)); sec, g = f(sk[a]); Move(sk[a], sec, True, g, fps=60 if sec > .9 else 90).solve().write(n, **extra)
