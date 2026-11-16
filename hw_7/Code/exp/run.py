import re, os, sys, subprocess, json, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.dirname(HERE)
ENV = dict(os.environ, BUZZ_INCLUDE_PATH="/usr/local/share/buzz/include")
BASE_ARGOS = open(os.path.join(CODE, "hw7.argos")).read()
BASE_BZZ = open(os.path.join(CODE, "hw7.bzz")).read()
ANSI = re.compile(r"\x1b\[[0-9;]*m")

def make(name, seed, secs, robots=10, boxes=5, cyls=5, rab=None, occl=True, angle=None, length=None, moving=1, T=None, K=None):
    d = os.path.join(HERE, "runs", name); os.makedirs(d, exist_ok=True)
    b = BASE_BZZ
    if angle is not None: b = re.sub(r"ANGLE_THRESHOLD = .*", f"ANGLE_THRESHOLD = {angle}", b)
    if length is not None: b = re.sub(r"LENGTH_THRESHOLD = .*", f"LENGTH_THRESHOLD = {length}", b)
    if T is not None: b = re.sub(r"\nT = .*", f"\nT = {T}", b)
    if K is not None: b = re.sub(r"\nK = .*", f"\nK = {K}", b)
    b = re.sub(r"MOVING = .*", f"MOVING = {moving}", b)
    b = b.replace("function step() {", 'tk = 0\nfunction step() {\n  tk = tk + 1\n  log("P ", id, " ", tk, " ", pose.position.x, " ", pose.position.y)')
    b = b.replace("    state = 1\n", '    state = 1\n    log("F ", id, " ", tk)\n')
    open(os.path.join(d, "c.bzz"), "w").write(b)
    subprocess.run(["bzzc", "c.bzz"], cwd=d, env=ENV, check=True, capture_output=True)
    s = BASE_ARGOS
    s = re.sub(r"<visualization>.*</visualization>", "", s, flags=re.S)
    s = s.replace("<params>", f'<params bytecode_file="{d}/c.bo" debug_file="{d}/c.bdb">')
    s = s.replace('length="0"', f'length="{secs}"').replace('random_seed="124"', f'random_seed="{seed}"')
    s = s.replace('noise_std_dev="0" />', 'noise_std_dev="0" />\n        <positioning implementation="default" />')
    s = s.replace('max_trials="100"', 'max_trials="10000"')
    q = re.findall(r'<entity quantity="\d+"', s)
    s = s.replace(q[0], f'<entity quantity="{robots}"', 1)
    parts = s.split('<entity quantity="5"')
    s = parts[0] + f'<entity quantity="{boxes}"' + parts[1] + f'<entity quantity="{cyls}"' + parts[2]
    if rab: s = s.replace('rab_data_size="100"', f'rab_data_size="100" rab_range="{rab}"')
    if not occl: s = s.replace('<range_and_bearing id="rab" />', '<range_and_bearing id="rab" check_occlusions="false" />')
    p = os.path.join(d, "c.argos"); open(p, "w").write(s)
    return d, p

def run(cfg):
    d, p = make(**cfg)
    out = subprocess.run(["argos3", "-c", p], cwd=d, env=ENV, capture_output=True, text=True).stdout
    pos, fires = [], []
    for line in ANSI.sub("", out).splitlines():
        if not line.startswith("BUZZ: "): continue
        f = line[6:].split()
        if f[0] == "P": pos.append((int(f[1]), int(f[2]), float(f[3]), float(f[4])))
        elif f[0] == "F": fires.append((int(f[1]), int(f[2])))
    return cfg, np.array(pos), fires

def diffusion_metrics(pos, robots):
    ids = sorted(set(pos[:, 0].astype(int)))
    stuck, cov = [], set()
    W = 30
    for r in ids:
        P = pos[pos[:, 0] == r]; P = P[np.argsort(P[:, 1])]
        xy = P[:, 2:4]
        disp = np.linalg.norm(xy[W:] - xy[:-W], axis=1)
        stuck.append(np.mean(disp < 0.05))
        for x, y in xy: cov.add((int((x + 2) / 0.2), int((y + 2) / 0.2)))
    T = int(pos[:, 1].max())
    grid = np.zeros((len(ids), T, 2))
    for i, r in enumerate(ids):
        P = pos[pos[:, 0] == r]; grid[i, P[:, 1].astype(int) - 1] = P[:, 2:4]
    D = np.linalg.norm(grid[:, None] - grid[None], axis=3)
    D[np.arange(len(ids)), np.arange(len(ids))] = 9
    contact = float(np.mean(D.min(axis=1) < 0.2))
    return float(np.mean(stuck)), len(cov) / 400.0, contact

def sync_time(fires, n, win=4):
    by_t = {}
    for r, t in fires: by_t.setdefault(t, set()).add(r)
    ts = sorted(by_t)
    for t in ts:
        s = set()
        for u in range(t - win, t + 1): s |= by_t.get(u, set())
        if len(s) == n: return t
    return None

def groups_at_end(fires, period=45):
    tmax = max(t for _, t in fires)
    ts = sorted(t for _, t in fires if t > tmax - period)
    return 1 + sum(1 for a, b in zip(ts, ts[1:]) if b - a > 4)

if __name__ == "__main__":
    which = sys.argv[1]
    seeds = range(1, 11)
    cfgs = []
    if which == "angle":
        for a in ["math.pi / 8", "math.pi / 4", "math.pi / 2", "3 * math.pi / 4", "math.pi"]:
            for s in seeds: cfgs.append(dict(name=f"ang_{a.replace(' ','').replace('/','d').replace('*','x')}_{s}", seed=s, secs=120, angle=a))
    if which == "length":
        for l in [0, 0.02, 0.05, 0.1, 0.2]:
            for s in seeds: cfgs.append(dict(name=f"len_{l}_{s}", seed=s, secs=120, length=l))
    if which == "crowd":
        for (r, b, c) in [(10, 5, 5), (30, 10, 10)]:
            for s in seeds: cfgs.append(dict(name=f"crowd_{r}_{s}", seed=s, secs=120, robots=r, boxes=b, cyls=c))
    if which == "sync":
        for rab in [3, 1]:
            for mv in [1, 0]:
                for s in seeds: cfgs.append(dict(name=f"sync_{rab}_{mv}_{s}", seed=s, secs=400, rab=rab, moving=mv))
    if which == "occl":
        for s in seeds: cfgs.append(dict(name=f"occl_{s}", seed=s, secs=400, rab=3, moving=0, occl=False))
    with ThreadPoolExecutor(20) as ex: res = list(ex.map(run, cfgs))
    rows = []
    for cfg, pos, fires in res:
        n = cfg.get("robots", 10)
        st, cv, ct = diffusion_metrics(pos, n)
        rows.append(dict(cfg, stuck=st, coverage=cv, contact=ct, sync=sync_time(fires, n), nfires=len(fires), groups=groups_at_end(fires)))
    json.dump(rows, open(os.path.join(HERE, f"res_{which}.json"), "w"), indent=1)
    print(len(rows), "done")
