#!/usr/bin/env python3
"""Module ablations of the ELGS pipeline (revision, reviewer 1 comments 2 and 3).

Every variant is calibrated by the rule used for all schemes in the paper: on validation
seed 103 of the training campaign, the gate parameter is the loosest grid value that opens
at most 1% of the honest validation vehicles. Output: data/sim_detector_abl.json (the
deployed sim_detector.json is not touched).

  ELGSnoCtx   one claim context: the moving-claim evidence threshold (0.7) and rates pooled
              over all beacons; alpha recalibrated.
  ELGSfirst   no sequential test: a tag is reported on its first evidence alarm; the
              evidence threshold is calibrated as for GS (stationary claims use max(t, 0.9)).
  ELGSnoHist  no temporal features: the forest is retrained on the ELGS training logs with
              every history feature set to its no-history value (as under GS); the test still
              runs per tag; rates and alpha recalibrated.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_sim_detector import load, OUT, FEAT, rf, export, TAU_EVID
from grids import ALPHA_GRID, TAU_GRID, BETA

info = json.load(open(os.path.join(OUT, "sim_detector.json")))
base = info["ELGS"]


def replay(va, rates, ctxcol="c"):
    """Mirror of RsuApp: one SPRT per (RSU, tag), restart at the lower boundary."""
    va = va.sort_values("t")
    attackers = set(va[va.attack != 0].vehicle)
    nb = va[~va.vehicle.isin(attackers)].vehicle.nunique()
    groups = [(g.a.values, g[ctxcol].values, veh) for (_, _, veh), g in va.groupby(["rsu", "link", "vehicle"])]
    res = {}
    for alpha in ALPHA_GRID:
        up, lo = np.log((1 - BETA) / alpha), np.log(BETA / (1 - alpha))
        opened = set()
        for a, c, veh in groups:
            L = 0.0
            for ai, ci in zip(a, c):
                pa, pb = rates[ci]
                L += np.log(pa / pb) if ai else np.log((1 - pa) / (1 - pb))
                if L <= lo: L = 0.0
                if L >= up: opened.add(veh); break
        res[alpha] = dict(benign_opened=len(opened - attackers), benign_total=int(nb),
                          attackers_opened=len(opened & attackers), attackers_total=len(attackers))
        print(alpha, res[alpha], flush=True)
    ok = [a for a, r in res.items() if r["benign_opened"] <= 0.01 * r["benign_total"]]
    return (max(ok) if ok else min(ALPHA_GRID)), {str(k): v for k, v in res.items()}


def lap(a, msk):
    return float((a[msk].sum() + 1) / (msk.sum() + 2))


out = {}
X = load("ELGS")
va = X[X.seed == 103].copy()
pv = np.load(os.path.join(OUT, "val_scores_ELGS.npy"))
y = va.label.values

# ---- one context
a = pv > TAU_EVID[0]
e = dict(base); r = (lap(a, y == 1), lap(a, y == 0))
e.update(tau_evid=TAU_EVID[0], tau_evid_stat=TAU_EVID[0], tpr=r[0], fpr=r[1], tpr_stat=r[0], fpr_stat=r[1])
va["a"] = a; va["c0"] = 0
print("ELGSnoCtx rates", r)
e["alpha"], e["calibration"] = replay(va, {0: r}, "c0")
out["ELGSnoCtx"] = e
print("ELGSnoCtx alpha", e["alpha"], flush=True)

# ---- no sequential test: report on the first evidence alarm of a tag
attackers = set(va[va.attack != 0].vehicle)
hon = ~va.vehicle.isin(attackers).values
nb = va[hon].vehicle.nunique()
stat = va.speed.values < 0.5
res = {}
for te in TAU_GRID:
    al = pv > np.where(stat, max(te, 0.9), te)
    res[te] = dict(benign_opened=int(va[hon & al].vehicle.nunique()), benign_total=int(nb),
                   attackers_alarmed=int(va[(va.attack.values != 0) & al].vehicle.nunique()))
    print("ELGSfirst", te, res[te])
ok = [t for t, rr in res.items() if rr["benign_opened"] <= 0.01 * rr["benign_total"]]
te = min(ok) if ok else max(res)
e = dict(base); e.update(tau_evid=te, tau_evid_stat=max(te, 0.9), calibration={str(k): v for k, v in res.items()})
out["ELGSfirst"] = e
print("ELGSfirst tau_e", te, flush=True)

# ---- no temporal features: history features at their no-history values (PpmdCommon.h::features)
def strip(d):
    d = d.copy()
    d["has_prev"] = 0.0
    for c in ("dt", "disp", "kin_resid", "accel", "head_dev", "impl_speed", "kin_mean"):
        d[c] = -1.0
    d["n_linked"] = 0.0
    d["rssi_drift"] = -999.0
    d["res_mean"] = d["rssi_res"]
    return d

Xs = strip(X)
tr, vs = Xs[Xs.seed != 103], Xs[Xs.seed == 103].copy()
m = rf().fit(tr[FEAT].values, tr.label.values)
ps = m.predict_proba(vs[FEAT].values)[:, 1]
path = os.path.join(OUT, "sim_rf_ELGSnoHist.txt"); export(m, path)
c = (vs.speed.values < 0.5).astype(int); yy = vs.label.values
a = ps > np.where(c == 1, TAU_EVID[1], TAU_EVID[0])
rates = {k: (lap(a, (yy == 1) & (c == k)), lap(a, (yy == 0) & (c == k))) for k in (0, 1)}
vs["a"] = a; vs["c"] = c
e = dict(base)
e.update(file=path, tpr=rates[0][0], fpr=rates[0][1], tpr_stat=rates[1][0], fpr_stat=rates[1][1],
         heldout_tpr=float((ps > 0.5)[yy == 1].mean()), heldout_fpr=float((ps > 0.5)[yy == 0].mean()))
print("ELGSnoHist rates", rates, "heldout", e["heldout_tpr"], e["heldout_fpr"])
e["alpha"], e["calibration"] = replay(vs, rates)
out["ELGSnoHist"] = e
print("ELGSnoHist alpha", e["alpha"], flush=True)

json.dump(out, open(os.path.join(OUT, "sim_detector_abl.json"), "w"), indent=1)
print("written", os.path.join(OUT, "sim_detector_abl.json"))
