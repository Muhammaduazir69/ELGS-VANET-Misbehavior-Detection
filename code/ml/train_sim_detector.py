#!/usr/bin/env python3
"""Train one RSU detector per scheme from that scheme's training runs.

The deployed forest is fitted on seeds 101+102; seed 103 is the validation
seed on which the SPRT alarm rates (per claim context, at the evidence
thresholds) and, in calibrate_sprt.py, alpha and the GS evidence threshold
are chosen. Evaluation uses seeds 1-5, which share no traffic or attackers.
Rates use Laplace smoothing, (alarms + 1) / (n + 2), instead of clipping.
Under GS nothing is linkable, so its logs carry the no-history feature values.
"""
import glob, json, os, subprocess, sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# PPMD_VARIANT=urban trains on the building-shadowing campaign and writes *_urban files
VAR = os.environ.get("PPMD_VARIANT", "")
SUF = f"_{VAR}" if VAR else ""
RES = os.path.join(ROOT, "code", "sim", "results", "utrain" if VAR == "urban" else "train")
OUT = os.path.join(ROOT, "data")
FEAT = ["d_obs", "rssi", "speed", "has_prev", "dt", "disp", "kin_resid", "accel", "head_dev", "impl_speed",
        "n_linked", "rssi_res", "rssi_drift", "kin_mean", "res_mean"]
TAU, TAU_EVID = 0.5, (0.7, 0.9)   # filtering threshold; evidence thresholds (moving, stationary claim)
OPP = os.environ.get("OMNETPP_ROOT", os.path.expanduser("~/omnetpp-6.0.3"))
SCHEMES = ("PKI", "GS", "ELGS")


def load(scheme):
    fr = []
    for f in sorted(glob.glob(os.path.join(RES, f"{os.path.basename(RES)}_{scheme}_s*.rsu*.features.csv"))):
        d = pd.read_csv(f); d["seed"] = int(f.split("_s")[-1].split(".")[0]); fr.append(d)
    d = pd.concat(fr, ignore_index=True)
    # three classes: falsified (label 1), beacons of honest vehicles (label 0), and truthful
    # beacons sent by attacker vehicles, which are neither and are left out
    d = d[~((d.attack != 0) & (d.label == 0))]
    return d[d.t >= 120].reset_index(drop=True)


def rf():
    return RandomForestClassifier(n_estimators=60, max_depth=14, min_samples_leaf=5, n_jobs=-1,
                                  random_state=7)  # natural class priors (see Section VII)


def export(model, path):
    with open(path, "w") as f:
        f.write(f"{len(model.estimators_)}\n")
        for est in model.estimators_:
            t = est.tree_
            v = t.value[:, 0, :]; p = v[:, 1] / v.sum(axis=1)
            f.write(f"{t.node_count}\n")
            for i in range(t.node_count):
                f.write(f"{t.feature[i] if t.children_left[i] >= 0 else -1} {t.threshold[i]:.9g} "
                        f"{t.children_left[i]} {t.children_right[i]} {p[i]:.6f}\n")


def evid_alarm(p, speed):
    return p > np.where(speed < 0.5, TAU_EVID[1], TAU_EVID[0])


def main():
    info = {}
    exe = os.path.join(ROOT, "code", "sim", "rf_bench")
    subprocess.check_call(["g++", "-O2", "-std=c++17", "-I", os.path.join(ROOT, "code", "sim", "ppmd", "src"),
                           "-I", f"{OPP}/VNDN/veins/src", "-I", f"{OPP}/include",
                           os.path.join(ROOT, "code", "sim", "rf_bench.cpp"), "-o", exe,
                           f"-L{OPP}/lib", f"-Wl,-rpath,{OPP}/lib", "-loppsim", "-loppcommon"])
    for sch in SCHEMES:
        X = load(sch)
        tr, va = X[X.seed != 103], X[X.seed == 103]
        m = rf().fit(tr[FEAT].values, tr.label.values)          # this is the deployed model
        pv = m.predict_proba(va[FEAT].values)[:, 1]
        y, c = va.label.values, (va.speed.values < 0.5).astype(int)
        a = evid_alarm(pv, va.speed.values)
        lap = lambda msk: float((a[msk].sum() + 1) / (msk.sum() + 2))
        r = {k: (lap((y == 1) & (c == k)), lap((y == 0) & (c == k))) for k in (0, 1)}
        np.save(os.path.join(OUT, f"val_scores_{sch}{SUF}.npy"), pv)       # reused by calibrate_sprt.py
        path = os.path.join(OUT, f"sim_rf_{sch}{SUF}.txt"); export(m, path)
        sample = os.path.join(OUT, "rf_bench_sample.csv")
        X[FEAT].sample(20000, random_state=1).to_csv(sample, index=False, header=False)
        us = float(subprocess.check_output(["taskset", "-c", "3", exe, path, sample]).decode().split()[0])
        f = lambda v: round(v, 6)
        info[sch] = dict(file=path, tau=TAU, tau_evid=TAU_EVID[0], tau_evid_stat=TAU_EVID[1],
                         tpr=f(r[0][0]), fpr=f(r[0][1]), tpr_stat=f(r[1][0]), fpr_stat=f(r[1][1]),
                         heldout_tpr=float((pv > TAU)[y == 1].mean()), heldout_fpr=float((pv > TAU)[y == 0].mean()),
                         heldout_stat_fpr=float((pv > TAU)[(y == 0) & (c == 1)].mean()),
                         heldout_move_fpr=float((pv > TAU)[(y == 0) & (c == 0)].mean()),
                         n_train=int(len(tr)), n_val=int(len(va)), malicious_share=float(X.label.mean()),
                         cost_us=round(us, 2), alpha=1e-4)
        print(sch, info[sch], flush=True)
    json.dump(info, open(os.path.join(OUT, f"sim_detector{SUF}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
