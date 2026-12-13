#!/usr/bin/env python3
"""Choose the SPRT false-opening level alpha per scheme (PKI, ELGS) on
validation seed 103 of the training campaign (disjoint from evaluation seeds
1-5). The replay mirrors RsuApp: one test per (RSU, link identifier),
context-stratified rates, restart at the lower boundary, one report per
identifier. alpha = largest grid value that opens at most 1% of honest
vehicles. GS has no linkable identifier and opens per evidence alarm."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_sim_detector import load, OUT, evid_alarm, SUF

info = json.load(open(os.path.join(OUT, f"sim_detector{SUF}.json")))
from grids import ALPHA_GRID as GRID, TAU_GRID, BETA
for sch in ("ELGS", "PKI"):
    m = info[sch]
    va = load(sch); va = va[va.seed == 103].copy()
    va["a"] = evid_alarm(np.load(os.path.join(OUT, f"val_scores_{sch}{SUF}.npy")), va.speed.values)
    va["c"] = (va.speed < 0.5).astype(int)
    va = va.sort_values("t")
    rates = {0: (m["tpr"], m["fpr"]), 1: (m["tpr_stat"], m["fpr_stat"])}
    attackers = set(va[va.attack != 0].vehicle)   # every attacker vehicle, also before its onset
    nb, na = va[~va.vehicle.isin(attackers)].vehicle.nunique(), len(attackers)
    groups = [(g.a.values, g.c.values, veh) for (_, _, veh), g in va.groupby(["rsu", "link", "vehicle"])]
    res = {}
    for alpha in GRID:
        up, lo = np.log((1 - BETA) / alpha), np.log(BETA / (1 - alpha))
        opened = set()
        for a, c, veh in groups:
            L = 0.0
            for ai, ci in zip(a, c):
                pa, pb = rates[ci]
                L += np.log(pa / pb) if ai else np.log((1 - pa) / (1 - pb))
                if L <= lo: L = 0.0
                if L >= up: opened.add(veh); break
        res[alpha] = dict(benign_opened=len(opened - attackers), benign_total=nb,
                          attackers_opened=len(opened & attackers), attackers_total=na)
        print(sch, alpha, res[alpha], flush=True)
    ok = [a for a, r in res.items() if r["benign_opened"] <= 0.01 * r["benign_total"]]
    info[sch]["alpha"] = max(ok) if ok else min(GRID)
    info[sch]["calibration"] = {str(k): v for k, v in res.items()}
    print(sch, "chosen alpha", info[sch]["alpha"])
# GS: every evidence alarm is opened, so the same 1% budget fixes the evidence threshold:
# the smallest tau_e (moving claims; stationary claims use max(tau_e, 0.9)) for which at most
# 1% of the honest validation vehicles raise any evidence alarm
va = load("GS"); va = va[va.seed == 103].copy()
pv = np.load(os.path.join(OUT, f"val_scores_GS{SUF}.npy"))
attackers = set(va[va.label == 1].vehicle) | set(va[va.attack != 0].vehicle)
hon = ~va.vehicle.isin(attackers).values
nb = va[hon].vehicle.nunique()
stat = va.speed.values < 0.5
gsres = {}
for te in TAU_GRID:
    a = pv > np.where(stat, max(te, 0.9), te)
    ben = va[hon & a].vehicle.nunique()
    att = va[(va.attack.values != 0) & a].vehicle.nunique()
    gsres[te] = dict(benign_opened=int(ben), benign_total=int(nb), attackers_alarmed=int(att))
    print("GS", te, gsres[te])
ok = [t for t, r in gsres.items() if r["benign_opened"] <= 0.01 * r["benign_total"]]
te = min(ok) if ok else max(gsres)
info["GS"].update(tau_evid=te, tau_evid_stat=max(te, 0.9), calibration={str(k): v for k, v in gsres.items()})
print("GS chosen tau_e", te)
json.dump(info, open(os.path.join(OUT, f"sim_detector{SUF}.json"), "w"), indent=1)
