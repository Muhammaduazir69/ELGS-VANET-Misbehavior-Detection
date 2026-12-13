#!/usr/bin/env python3
"""Re-linking of honest vehicles across handle changes by a coalition of all
RSUs (dense deployment, training campaign seeds 101-103).

Each RSU log row carries the handle the RSU saw (epoch tag under ELGS, current
pseudonym under PKI) and the claimed kinematics. Merging all RSUs gives the
coalition's view. A handle change is the moment a vehicle's handle differs from
its previous one. The coalition links every handle that ended to a handle that
started within GAP seconds, by constant-velocity prediction and a minimum-cost
assignment (Hungarian method) over all handles ending in the same window.
Success = the honest vehicle's old handle is linked to its own new handle.
"""
import glob, json, os
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.abspath(__file__))
GAP, GATE = 1.0, 60.0


def coalition(scheme, seed):
    fr = [pd.read_csv(f, usecols=["t", "vehicle", "attack", "ghost", "px", "py", "vx", "vy", "link"])
          for f in glob.glob(os.path.join(HERE, "results", "train", f"train_{scheme}_s{seed}.rsu*.features.csv"))]
    d = pd.concat(fr).sort_values("t").drop_duplicates(["link", "t"])
    return d[d.t >= 150]


def evaluate(d):
    g = d.groupby("link")
    first, last = g.head(1).set_index("link"), g.tail(1).set_index("link")
    # true successor: next handle of the same honest vehicle (ghost handles excluded)
    hon = d[(d.attack == 0)]
    seq = hon.groupby("vehicle").link.apply(lambda s: list(dict.fromkeys(s)))
    succ = {a: b for links in seq for a, b in zip(links[:-1], links[1:])}
    ends = last.loc[last.index.isin(list(succ))].sort_values("t")
    st_t, st_x, st_y, st_id = first.t.values, first.px.values, first.py.values, first.index.values
    hit = tot = 0
    times = ends.t.values; i = 0
    while i < len(ends):
        j = i
        while j < len(ends) and times[j] - times[i] <= GAP:
            j += 1
        blk = ends.iloc[i:j]
        # every handle that ended in this window competes, not only honest ones
        comp = last[(last.t >= times[i]) & (last.t <= times[j - 1])]
        cand = np.where((st_t > times[i]) & (st_t <= times[j - 1] + GAP))[0]
        match = {}
        if len(cand):
            C = np.full((len(comp), len(cand)), 1e6)
            for a, (h, r) in enumerate(comp.iterrows()):
                dt = st_t[cand] - r.t
                px, py = r.px + r.vx * dt, r.py + r.vy * dt
                dist = np.hypot(st_x[cand] - px, st_y[cand] - py)
                C[a] = np.where((dt > 0) & (dt <= GAP) & (dist < GATE), dist, 1e6)
            ra, ca = linear_sum_assignment(C)
            match = {comp.index[a]: st_id[cand[b]] for a, b in zip(ra, ca) if C[a, b] < 1e6}
        for h in blk.index:
            tot += 1; hit += int(match.get(h) == succ[h])
        i = j
    return hit, tot


def main():
    out = {}
    for sch in ("ELGS", "PKI"):
        H = T = 0
        for s in (101, 102, 103):
            h, t = evaluate(coalition(sch, s)); H += h; T += t
        out[sch] = dict(hit=H, changes=T, success=H / max(T, 1))
        print(sch, out[sch], flush=True)
    json.dump(out, open(os.path.join(HERE, "..", "..", "data", "handle_tracking.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
