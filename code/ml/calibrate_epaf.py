#!/usr/bin/env python3
"""Detector and gate for the re-implemented EPAF baseline (Zhao et al., Future Internet 2026).

As for every scheme: the forest is fitted on EPAF's own training runs (seeds 101+102), rates on
validation seed 103. EPAF specifies no detector and no report threshold ("if a vehicle is found
to have any misbehaviour, a FN forwards ... to TA"), so the RSU reports a pseudonym on its first
evidence alarm and the 1% rule fixes the evidence threshold, exactly as for GS.
Output: data/sim_detector_epaf.json.
"""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_sim_detector import load, OUT, FEAT, rf, export, ROOT, TAU
from grids import TAU_GRID

X = load("EPAF")
tr, va = X[X.seed != 103], X[X.seed == 103].copy()
m = rf().fit(tr[FEAT].values, tr.label.values)
pv = m.predict_proba(va[FEAT].values)[:, 1]
path = os.path.join(OUT, "sim_rf_EPAF.txt"); export(m, path)
sample = os.path.join(OUT, "rf_bench_sample_epaf.csv")
X[FEAT].sample(20000, random_state=1).to_csv(sample, index=False, header=False)
us = float(subprocess.check_output(["taskset", "-c", "3", os.path.join(ROOT, "code", "sim", "rf_bench"), path, sample]).decode().split()[0])
y = va.label.values
attackers = set(va[va.attack != 0].vehicle)
hon = ~va.vehicle.isin(attackers).values
nb = va[hon].vehicle.nunique()
stat = va.speed.values < 0.5
res = {}
for te in TAU_GRID:
    a = pv > np.where(stat, max(te, 0.9), te)
    res[te] = dict(benign_opened=int(va[hon & a].vehicle.nunique()), benign_total=int(nb),
                   attackers_alarmed=int(va[(va.attack.values != 0) & a].vehicle.nunique()))
    print("EPAF", te, res[te], flush=True)
ok = [t for t, r in res.items() if r["benign_opened"] <= 0.01 * r["benign_total"]]
te = min(ok) if ok else max(res)
c = stat.astype(int)
a = pv > np.where(stat, max(te, 0.9), te)
lap = lambda msk: float((a[msk].sum() + 1) / (msk.sum() + 2))
info = dict(file=path, tau=TAU, tau_evid=te, tau_evid_stat=max(te, 0.9),
            tpr=lap((y == 1) & (c == 0)), fpr=lap((y == 0) & (c == 0)),
            tpr_stat=lap((y == 1) & (c == 1)), fpr_stat=lap((y == 0) & (c == 1)),
            heldout_tpr=float((pv > TAU)[y == 1].mean()), heldout_fpr=float((pv > TAU)[y == 0].mean()),
            n_train=int(len(tr)), n_val=int(len(va)), malicious_share=float(X.label.mean()),
            cost_us=round(us, 2), alpha=1e-4, calibration={str(k): v for k, v in res.items()})
json.dump({"EPAF": info}, open(os.path.join(OUT, "sim_detector_epaf.json"), "w"), indent=1)
print("EPAF", {k: v for k, v in info.items() if k != "calibration"})
