"""Steps in the world: every foot stands still on its own spot while the body moves over it. For starting, stopping, turning and leaping.
The clip stays in place; 'travel' [[time, side, ahead, turn], ...] says how the game must move the animal meanwhile."""
from poses import *
from scipy.integrate import cumulative_trapezoid
def steps(sk, gaitf, legs, duty, lift, sec, phi1, speed, turn=None, last=None, pose=None, hold=.0, lead=.0, centre=None, heel=.5):
    """phi: cycles walked. speed(phi), turn(phi): body heights and radians per cycle. Before the first lift the feet stand as in the pose; from phi = last on they step into it"""
    pose = pose or make(sk)['stand']; fps = 120; T = lead + phi1 * sec + hold; t = np.linspace(0, T, int(T * fps) + 1); ph = np.clip((t - lead) / sec, 0, phi1); g = np.linspace(-1, phi1 + 2, 1500); sp = np.array([speed(x) for x in g]); tr = np.array([turn(x) if turn else 0. for x in g]); S0 = cumulative_trapezoid(sp, g, initial=0); Y0 = cumulative_trapezoid(tr, g, initial=0); S0 -= np.interp(0, g, S0); Y0 -= np.interp(0, g, Y0)
    X = cumulative_trapezoid(np.sin(Y0) * sp, g, initial=0); Z = cumulative_trapezoid(np.cos(Y0) * sp, g, initial=0); X -= np.interp(0, g, X); Z -= np.interp(0, g, Z); at = lambda p: np.array([np.interp(p, g, X), np.interp(p, g, Z), np.interp(p, g, Y0)]); H = sk.high; spots = {}
    for k in FEET:
        du = duty[k[:-2]]; r = sk.leg[k]['r'][-1] / H; off = np.asarray(pose[k]['pos'], float) if k in pose and 'pos' in pose[k] else np.zeros(3); rest = np.array([r[0] + off[0], r[2] + off[2]]); ct = (centre or {}).get(k[:-2], 0.); sg = sk.leg[k]['sign']; wd = (centre or {}).get('w', 0.); q = []; td = legs[k] - 1
        while td < phi1 + 1:
            lo = td + du
            if lo > (0 if standing else du - 1):
                walk = at(td + du / 2); home = last is not None and td >= last; b = at(phi1) if home else walk; l = rest if home else np.array([r[0] - sg * wd, r[2] + ct]); c, s = math.cos(b[2]), math.sin(b[2]); w = np.array([b[0] + c * l[0] + s * l[1], b[1] - s * l[0] + c * l[1]]); first = standing and not q
                if first: w, yaw = rest, 0.
                else: yaw = b[2]
                q.append((-9 if first else td, 99 if home and not first else lo, w, yaw))
                if home and not first: break
            td += 1
        spots[k] = q
    return t, ph, at, spots
standing = True; start_standing = True
def planned(sk, gaitf, legs, duty, lift, sec, phi1, speed, turn=None, last=None, lead=0., hold=0., begin='stand', centre=None, heel=.5, curl=.8, fold=1.1, w_in=None, extra=None):
    global standing; standing = begin == 'stand'; P = make(sk)['stand']; t, ph, at, spots = steps(sk, gaitf, legs, duty, lift, sec, phi1, speed, turn, last, P, hold, lead, centre, heel); T = t[-1]; H = sk.high; w_in = w_in or (lambda p: 1.)
    def f(x):
        p = float(np.interp(x, t, ph)); b = at(p); u = w_in(p); g = gaitf((p % 1) * sec); base = {k: v for k, v in g.items() if k not in FEET}; o = mix({k: v for k, v in P.items() if k not in FEET}, base, u); c, s = math.cos(b[2]), math.sin(b[2])
        for k in FEET:
            r = sk.leg[k]['r'][-1] / H; q = spots[k]; fore = k[:5] == 'front'; i = max((j for j, z in enumerate(q) if z[0] <= p), default=0); lo = q[i][1]; w, yaw = q[i][2], q[i][3]; d = dict(roll=0., pitch=0., fold=0., bias=0., air=0., plant=1., past=0.); y = 0.
            if p > lo and i + 1 < len(q):
                v = (p - lo) / (q[i + 1][0] - lo); e = float(quint(v)); w = w * (1 - e) + q[i + 1][2] * e; yaw = yaw * (1 - e) + q[i + 1][3] * e; size = min(1., np.linalg.norm(q[i + 1][2] - q[i][2]) / .5 + .35); bu = float(bump(v, .85)); cu = curl * size * bu; y = lift[k[:-2]] * size * bu + sk.tiplen[k[:-2]] / H * math.sin(max(cu, 0)); d.update(pitch=cu, fold=fold * size * bu if fore else .2 * bu, bias=.2 * bu, air=1. - float(step(v, .78, 1.)), plant=0., roll=heel * size * (1 - float(step(v, 0, .3))), past=(.9 * size * bu if sk.leg[k]['toe'] else 0.))
            elif lo < 90 and p > lo - .18: z = float(step((p - lo + .18) / .18, 0, 1)) ** 1.3; nx = q[i + 1][2] if i + 1 < len(q) else w; size = min(1., np.linalg.norm(nx - w) / .5 + .35); d.update(roll=heel * size * z, plant=1 - float(step(z, 0, .15)), bias=-.3 * z if not fore else 0.)
            l = np.array([c * (w[0] - b[0]) - s * (w[1] - b[1]), s * (w[0] - b[0]) + c * (w[1] - b[1])]); d['pos'] = [l[0] - r[0], y, l[1] - r[2]]; d['yaw'] = yaw - b[2]; d['ratio'] = g[k].get('ratio', .8); d['scap_k'] = g[k].get('scap_k', .4) * u + .38 * (1 - u); d['rise'] = g[k].get('rise', 0) * u if isinstance(g[k].get('rise', 0), (int, float, np.floating)) else 0.; o[k] = d
        return plus(o, extra(p)) if extra else o
    n = max(8, int(T * 20)); ts = np.linspace(0, T, n + 1); trav = [[round(float(x), 4)] + [round(float(v), 4) for v in at(float(np.interp(x, t, ph)))] for x in ts]; return T, f, trav
from gaits import quint, bump
