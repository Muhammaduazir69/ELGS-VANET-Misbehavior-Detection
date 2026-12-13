#!/usr/bin/env python3
"""Cryptographic linkability across RSU coverage gaps (honest vehicles).

From the RSU physical reception logs (every beacon decoded by the radio, including
beacons later dropped for a missing certificate) of the sparse deployment (6 RSUs, 20 mW radios,
seeds 101-103), every
honest vehicle's receptions at any RSU are merged in time. A coverage gap is
a period of more than GAP_MIN seconds in which no RSU received the vehicle.
For each gap we ask whether the last beacon before it and the first after it
carry the same handle under each identifier policy:
  static           - one identifier for the whole run
  pseudonym P=60s  - independent random phase per vehicle (IEEE 1609.2 style)
  epoch tag L      - synchronized epochs, floor(t/L)
  GS               - never linkable
Writes data/gap_linkability.csv and prints the comparison with Eq. (12).
"""
import glob, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
GAP_MIN = 2.0
rng = np.random.default_rng(5)


def main():
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "results", "sparse", "sparse_ELGS_s*.rsu*.rx.csv"))):
        seed = int(f.split("_s")[-1].split(".")[0])
        d = pd.read_csv(f, usecols=["t", "vehicle", "attack"])
        d = d[(d.attack == 0) & (d.t >= 150)]
        d["seed"] = seed; rows.append(d)
    d = pd.concat(rows).sort_values(["seed", "vehicle", "t"])
    gaps = []
    covered = total = 0.0
    for (seed, v), g in d.groupby(["seed", "vehicle"]):
        t = np.unique(np.round(g.t.values, 3))
        if len(t) < 2:
            continue
        dt = np.diff(t)
        total += t[-1] - t[0]; covered += dt[dt <= GAP_MIN].sum()
        phase = rng.uniform(0, 60)
        for a, b in zip(t[:-1][dt > GAP_MIN], t[1:][dt > GAP_MIN]):
            gaps.append(dict(seed=seed, vehicle=v, t0=a, t1=b, g=b - a, phase=phase))
    G = pd.DataFrame(gaps)
    G["pseudonym60"] = (np.floor((G.t0 + G.phase) / 60) == np.floor((G.t1 + G.phase) / 60)).astype(int)
    for L in (5, 10, 30, 60, 120):
        G[f"epoch{L}"] = (np.floor(G.t0 / L) == np.floor(G.t1 / L)).astype(int)
        G[f"model{L}"] = np.maximum(0, 1 - G.g / L)
    G.to_csv(os.path.join(HERE, "..", "..", "data", "gap_linkability.csv"), index=False)
    print(f"{len(G)} gaps from {G.groupby(['seed','vehicle']).ngroups} honest vehicles; "
          f"coverage share {covered/total:.3f}; median gap {G.g.median():.1f} s")
    cols = ["pseudonym60"] + [f"epoch{L}" for L in (5, 10, 30, 60, 120)]
    print("linkable share:", G[cols].mean().round(3).to_dict())
    print("Eq.(12) mean prediction:", {L: round(G[f"model{L}"].mean(), 3) for L in (5, 10, 30, 60, 120)})


if __name__ == "__main__":
    main()
