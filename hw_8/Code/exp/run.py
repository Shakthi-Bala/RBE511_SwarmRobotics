import re, os, sys, subprocess, json
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.dirname(HERE)
ENV = dict(os.environ, BUZZ_INCLUDE_PATH="/usr/local/share/buzz/include")
BASE_ARGOS = open(os.path.join(CODE, "hw8.argos")).read()
BASE_BZZ = open(os.path.join(CODE, "hw8_counting.bzz")).read()
ANSI = re.compile(r"\x1b\[[0-9;]*m")

GRID = """<distribute>
      <position method="grid" center="0,0,0" distances="{d},{d},0" layout="{n},{n},1" />
      <orientation method="uniform" min="0,0,0" max="360,0,0" />
      <entity quantity="{q}" max_trials="100">
        <foot-bot id="fb" rab_data_size="100" rab_range="{rab}">
          <controller config="bfc" />
        </foot-bot>
      </entity>
    </distribute>"""


def make(name, seed, n, P, R, moving=0, rab=1.0, spacing=0.4):
    d = os.path.join(HERE, "runs", name)
    os.makedirs(d, exist_ok=True)
    b = BASE_BZZ
    b = re.sub(r"\nP = .*", f"\nP = {P}", b)
    b = re.sub(r"\nR = .*", f"\nR = {R}", b)
    b = re.sub(r"MOVING = .*", f"MOVING = {moving}", b)
    b = b.replace("  show_state()\n}", '  show_state()\n  if((state == DONE) and (logged != 1)) {\n    log("D ", id, " ", count)\n    logged = 1\n  }\n}')
    open(os.path.join(d, "c.bzz"), "w").write(b)
    subprocess.run(["bzzc", "c.bzz"], cwd=d, env=ENV, check=True, capture_output=True)
    s = BASE_ARGOS
    s = re.sub(r"<visualization>.*</visualization>", "", s, flags=re.S)
    s = s.replace("<params>", f'<params bytecode_file="{d}/c.bo" debug_file="{d}/c.bdb">')
    secs = int(40 / P / 10) + 60
    s = s.replace('length="0"', f'length="{secs}"').replace('random_seed="124"', f'random_seed="{seed}"')
    blocks = re.findall(r"<distribute>.*?</distribute>", s, flags=re.S)
    s = s.replace(blocks[0], GRID.format(d=spacing, n=n, q=n * n, rab=rab))
    for blk in blocks[1:]:
        s = s.replace(blk, "")
    p = os.path.join(d, "c.argos")
    open(p, "w").write(s)
    return d, p


def run(cfg):
    d, p = make(**cfg)
    out = subprocess.run(["argos3", "-c", p], cwd=d, env=ENV, capture_output=True, text=True).stdout
    counts = []
    for line in ANSI.sub("", out).splitlines():
        if line.startswith("BUZZ: D"):
            counts.append(int(line.split()[-1]))
    return dict(cfg, counts=counts)


if __name__ == "__main__":
    which = sys.argv[1]
    seeds = range(1, 6)
    cfgs = []
    if which == "sweep":
        for n in [3, 5, 7, 9]:
            for P in [0.002, 0.005, 0.01, 0.02, 0.05]:
                for R in [2, 5, 10, 20]:
                    for s in seeds:
                        cfgs.append(dict(name=f"sw_{n}_{P}_{R}_{s}", seed=s, n=n, P=P, R=R))
    if which == "low":
        for n in [3, 5, 7, 9]:
            for R in [2, 5]:
                for s in seeds:
                    cfgs.append(dict(name=f"lo_{n}_{R}_{s}", seed=s, n=n, P=0.001, R=R))
    if which == "moving":
        for n in [3, 5, 7, 9]:
            for mv in [0, 1]:
                for s in range(1, 11):
                    cfgs.append(dict(name=f"mv_{n}_{mv}_{s}", seed=s, n=n, P=0.005, R=5, moving=mv))
    if which == "range":
        for n in [3, 5, 7, 9]:
            for R in [2, 5, 10, 20]:
                for s in seeds:
                    cfgs.append(dict(name=f"rg_{n}_{R}_{s}", seed=s, n=n, P=0.005, R=R, rab=3.0))
    with ThreadPoolExecutor(20) as ex:
        rows = list(ex.map(run, cfgs))
    json.dump(rows, open(os.path.join(HERE, f"res_{which}.json"), "w"))
    print(len(rows), "done")
