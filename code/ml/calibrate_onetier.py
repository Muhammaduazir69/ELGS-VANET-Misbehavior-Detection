#!/usr/bin/env python3
"""Ablation of the two-tier gate: ELGS with one threshold (evidence = filtering,
p > 0.5 in both contexts). Rates and alpha are obtained exactly as for ELGS
(out-of-fold on seed 103; largest grid alpha opening <= 1% of honest vehicles),
so the ablation differs from ELGS in the evidence thresholds only."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_sim_detector import load, OUT

info = json.load(open(os.path.join(OUT, "sim_detector.json")))
e = dict(info["ELGS"])
va = load("ELGS"); va = va[va.seed == 103].copy()
pv = np.load(os.path.join(OUT, "val_scores_ELGS.npy"))
va["a"] = pv > 0.5
va["c"] = (va.speed < 0.5).astype(int)
y, c = va.label.values, va.c.values
lap = lambda msk: float((va.a.values[msk].sum() + 1) / (msk.sum() + 2))
e.update(tau_evid=0.5, tau_evid_stat=0.5,
         tpr=lap((y == 1) & (c == 0)), fpr=lap((y == 0) & (c == 0)),
         tpr_stat=lap((y == 1) & (c == 1)), fpr_stat=lap((y == 0) & (c == 1)))
va = va.sort_values("t")
rates = {0: (e["tpr"], e["fpr"]), 1: (e["tpr_stat"], e["fpr_stat"])}
attackers = set(va[va.attack != 0].vehicle)
nb = va[~va.vehicle.isin(attackers)].vehicle.nunique()
groups = [(g.a.values, g.c.values, veh) for (_, _, veh), g in va.groupby(["rsu", "link", "vehicle"])]
res = {}
from grids import ALPHA_GRID
for alpha in ALPHA_GRID:
    up, lo = np.log(0.99 / alpha), np.log(0.01 / (1 - alpha))
    opened = set()
    for a, cc, veh in groups:
        L = 0.0
        for ai, ci in zip(a, cc):
            pa, pb = rates[ci]
            L += np.log(pa / pb) if ai else np.log((1 - pa) / (1 - pb))
            if L <= lo: L = 0.0
            if L >= up: opened.add(veh); break
    res[alpha] = dict(benign_opened=len(opened - attackers), benign_total=nb, attackers_opened=len(opened & attackers),
                      attackers_total=len(attackers))
    print(alpha, res[alpha])
ok = [a for a, r in res.items() if r["benign_opened"] <= 0.01 * r["benign_total"]]
e["alpha"] = max(ok) if ok else min(res)
e["calibration"] = {str(k): v for k, v in res.items()}
info["ELGS1"] = e
json.dump(info, open(os.path.join(OUT, "sim_detector.json"), "w"), indent=1)
print("ELGS1", {k: e[k] for k in ("tpr", "fpr", "tpr_stat", "fpr_stat", "alpha")})
