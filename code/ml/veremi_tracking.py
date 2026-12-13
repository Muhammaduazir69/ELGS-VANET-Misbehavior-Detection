#!/usr/bin/env python3
"""Tracking study on VeReMi ground-truth beacon trajectories.

A global passive eavesdropper hears every benign beacon (true positions, as
VeReMi v1 adds no GPS noise unless sigma > 0). The sender handle changes every
L seconds, either synchronously for all vehicles (epoch tags) or with an
independent random phase per vehicle (asynchronous pseudonym change). At each
change the eavesdropper links ended handles to newly started ones by
constant-velocity prediction and a minimum-cost assignment. Success = fraction
of true handle changes linked to the correct successor.
"""
import glob, json, os, sys
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TRAJ = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/datasets/VeReMi/features/traj")
GAP, GATE = 1.6, 60.0      # seconds to look ahead for a successor; metres of gating


def run_one(tr, L, sync, sigma, rng):
    tr = tr[tr.gtType == 0].sort_values("t")
    if sigma > 0:
        tr = tr.assign(x=tr.x + rng.normal(0, sigma, len(tr)), y=tr.y + rng.normal(0, sigma, len(tr)))
    senders = tr.sender.unique()
    phase = {s: (0.0 if sync else rng.uniform(0, L)) for s in senders}
    ph = tr.sender.map(phase).values
    k = np.floor((tr.t.values + ph) / L).astype(np.int64)
    tr = tr.assign(h=tr.sender.astype(np.int64).values * 100000 + k)
    g = tr.groupby("h")
    first, last = g.head(1).set_index("h"), g.tail(1).set_index("h")
    # true successor of each handle: same sender, next index
    nxt = {h: h + 1 for h in last.index if (h + 1) in first.index}
    ends = [h for h in last.index if h in nxt]
    if not ends:
        return 0, 0
    E = last.loc[last.index.isin(set(last.index))]
    starts = first.index.values
    st_t, st_x, st_y = first.t.values, first.x.values, first.y.values
    hit = tot = 0
    # resolve change events in time windows of GAP seconds (all ends in a window compete)
    end_df = last.loc[ends].sort_values("t")
    times = end_df.t.values
    i = 0
    while i < len(end_df):
        j = i
        while j < len(end_df) and times[j] - times[i] <= GAP:
            j += 1
        blk = end_df.iloc[i:j]
        lo, hi = times[i], times[j - 1] + GAP
        cand = np.where((st_t > lo) & (st_t <= hi))[0]
        if len(cand):
            C = np.full((len(blk), len(cand)), 1e6)
            for a, (h, r) in enumerate(blk.iterrows()):
                dt = st_t[cand] - r.t
                ok = (dt > 0) & (dt <= GAP)
                px, py = r.x + r.vx * dt, r.y + r.vy * dt
                dist = np.hypot(st_x[cand] - px, st_y[cand] - py)
                C[a] = np.where(ok & (dist < GATE), dist, 1e6)
            ra, ca = linear_sum_assignment(C)
            match = {blk.index[a]: starts[cand[b]] for a, b in zip(ra, ca) if C[a, b] < 1e6}
        else:
            match = {}
        for h in blk.index:
            tot += 1; hit += int(match.get(h) == nxt[h])
        i = j
    return hit, tot


def main():
    files = sorted(glob.glob(os.path.join(TRAJ, "A*.pkl")))
    rng = np.random.default_rng(11)
    rows = []
    for f in files:
        name = os.path.basename(f)[:-4]
        start = int(name.split("_s")[1].split("_")[0])
        tr = pd.read_pickle(f)
        for L in (2, 5, 10, 20, 50):
            for sync in (True, False):
                for sigma in (0.0, 5.0):
                    h, t = run_one(tr, L, sync, sigma, rng)
                    rows.append(dict(run=name, start=start, L=L, sync=sync, sigma=sigma, hit=h, tot=t,
                                     vehicles=int(tr[tr.gtType == 0].sender.nunique())))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(ROOT, "data", "veremi_tracking.csv"), index=False)
    s = df.groupby(["start", "L", "sync", "sigma"])[["hit", "tot"]].sum()
    s["success"] = s.hit / s.tot
    print(s.round(3).to_string())


if __name__ == "__main__":
    main()
