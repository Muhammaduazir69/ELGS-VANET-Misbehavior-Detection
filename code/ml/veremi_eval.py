#!/usr/bin/env python3
"""VeReMi evaluation of identity-free detection under bounded linkability.

Protocol: the 225 VeReMi runs are split by repetition, reps 0-2 train and 3-4
test, so no run or attacker set appears on both sides (the LuST traffic itself is
shared by all repetitions of a start time). Labels mark beacons whose claimed
position differs from the sender's true position (ground truth). Every model uses the
same features, the same training subsample and the threshold 0.5.

Outputs (data/veremi_*.json|csv):
  tradeoff  - RF metrics per linkability regime L, with run-bootstrap CIs
  models    - classifier comparison at L in {0, 10, inf}
  rules     - plausibility-rule baseline tuned on the training split
  breakdown - per attack type / density / attacker fraction for the RF at L=10
"""
import glob, json, os, sys, time
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FEATDIR = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/datasets/VeReMi/features")
OUT = os.path.join(ROOT, "data")
LS = ["0", "2", "5", "10", "20", "50", "inf"]
SHARED = ["d_obs", "rssi", "speed"]
LINKED = ["has_prev", "dt", "disp", "kin_resid", "accel", "head_dev", "impl_speed", "n_linked"]
LONG = ["kin_mean", "res_mean"]
NTRAIN = 400_000
RNG = np.random.default_rng(2026)


def cols(L):
    # same order as PpmdCommon.h::features()
    return SHARED + [f"{c}_L{L}" for c in LINKED] + ["rssi_res", f"rssi_drift_L{L}"] + [f"{c}_L{L}" for c in LONG]


def load():
    fr = []
    for f in sorted(glob.glob(os.path.join(FEATDIR, "A*.pkl"))):
        d = pd.read_pickle(f)
        d["run"] = os.path.basename(f)[:-4]
        fr.append(d)
    d = pd.concat(fr, ignore_index=True)
    # truthful beacons of attackers (eventual stop before freezing) are neither class
    d = d[~((d.sender_attacker == 1) & (d.label == 0))].reset_index(drop=True)
    for c in d.columns:
        if d[c].dtype == np.float64 and c not in ("t",):
            d[c] = d[c].astype(np.float32)
    return d


def metrics(y, p, thr=0.5):
    a = p > thr
    tp = int((a & (y == 1)).sum()); fp = int((a & (y == 0)).sum())
    fn = int((~a & (y == 1)).sum()); tn = int((~a & (y == 0)).sum())
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    out = dict(acc=(tp + tn) / len(y), prec=prec, rec=rec, f1=f1, fpr=fp / max(fp + tn, 1),
               tp=tp, fp=fp, fn=fn, tn=tn)
    try:
        out["auroc"] = float(roc_auc_score(y, p))
    except ValueError:
        out["auroc"] = float("nan")
    return out


def boot_f1(df, p, B=500):
    """95% CI of F1 by resampling test runs with replacement."""
    runs = df["run"].values
    uniq, inv = np.unique(runs, return_inverse=True)
    y = df["label"].values; a = p > 0.5
    tp = np.bincount(inv, (a & (y == 1)).astype(float), len(uniq))
    fp = np.bincount(inv, (a & (y == 0)).astype(float), len(uniq))
    fn = np.bincount(inv, (~a & (y == 1)).astype(float), len(uniq))
    vals = []
    for _ in range(B):
        s = RNG.integers(0, len(uniq), len(uniq))
        TP, FP, FN = tp[s].sum(), fp[s].sum(), fn[s].sum()
        vals.append(2 * TP / max(2 * TP + FP + FN, 1))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def rf():
    return RandomForestClassifier(n_estimators=60, max_depth=14, min_samples_leaf=5, n_jobs=-1,
                                  random_state=7)  # natural class priors (see Section VII)


def models():
    return {
        "DT": DecisionTreeClassifier(max_depth=14, min_samples_leaf=5, random_state=7),
        "NB": GaussianNB(),
        "LR": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "kNN": make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5, n_jobs=-1)),
        "MLP": make_pipeline(StandardScaler(), MLPClassifier((64, 32), max_iter=60, early_stopping=True, random_state=7)),
        "HGB": HistGradientBoostingClassifier(max_iter=300, random_state=7),
        "RF": rf(),
    }


def rules(tr, te, L):
    """F2MD-style plausibility checks; thresholds chosen on the training split."""
    c = cols(L)
    def flag(d, art, kin, vmax):
        f = d["d_obs"].values > art
        hp = d[c[3]].values > 0
        f |= hp & (d[c[6]].values > kin)
        f |= hp & (d[c[9]].values > vmax)
        return f.astype(float)
    best = None
    for art in (400, 600, 800, 1000):
        for kin in (5, 10, 20, 40):
            for vmax in (40, 60, 80):
                m = metrics(tr.label.values, flag(tr, art, kin, vmax))
                if best is None or m["f1"] > best[0]:
                    best = (m["f1"], art, kin, vmax)
    _, art, kin, vmax = best
    m = metrics(te.label.values, flag(te, art, kin, vmax))
    m.update(art=art, kin=kin, vmax=vmax)
    return m


def main():
    t0 = time.time()
    d = load()
    print(len(d), "rows", d.run.nunique(), "runs", f"{time.time()-t0:.0f}s", flush=True)
    tr_all, te = d[d.rep <= 2], d[d.rep >= 3]
    idx = RNG.choice(len(tr_all), min(NTRAIN, len(tr_all)), replace=False)
    tr = tr_all.iloc[idx]
    summary = dict(rows=int(len(d)), runs=int(d.run.nunique()), train_rows=int(len(tr)), test_rows=int(len(te)),
                   test_malicious_share=float(te.label.mean()))
    trade, preds = {}, {}
    for L in LS:
        m = rf().fit(tr[cols(L)].values, tr.label.values)
        p = m.predict_proba(te[cols(L)].values)[:, 1]
        r = metrics(te.label.values, p); r["f1_ci"] = boot_f1(te, p)
        r["per_attack_f1"] = {int(a): metrics(te.label.values[te.attackType.values == a], p[te.attackType.values == a])["f1"]
                              for a in sorted(te.attackType.unique())}
        r["per_attack_rec"] = {int(a): metrics(te.label.values[te.attackType.values == a], p[te.attackType.values == a])["rec"]
                               for a in sorted(te.attackType.unique())}
        trade[L] = r; preds[L] = p
        print("L", L, {k: round(v, 4) for k, v in r.items() if isinstance(v, float)}, flush=True)
    json.dump(dict(summary=summary, tradeoff=trade), open(os.path.join(OUT, "veremi_tradeoff.json"), "w"), indent=1)
    # breakdown at L=10 (default operating point of the paper)
    p = preds["10"]; rows = []
    for (a, s, pr), g in te.assign(p=p).groupby(["attackType", "start", "prob"]):
        r = metrics(g.label.values, g.p.values); rows.append(dict(attack=int(a), start=int(s), prob=float(pr), **r))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "veremi_breakdown_L10.csv"), index=False)
    # classifier comparison (equal protocol)
    comp = {}
    sub = tr   # every model sees the same 400k training rows and the full test split
    for L in ("0", "10", "inf"):
        comp[L] = {}
        for name, mdl in models().items():
            t1 = time.time(); mdl.fit(sub[cols(L)].values, sub.label.values)
            pp = mdl.predict_proba(te[cols(L)].values)[:, 1]
            r = metrics(te.label.values, pp); r["fit_s"] = time.time() - t1
            r["per_attack_f1"] = {int(a): metrics(te.label.values[te.attackType.values == a], pp[te.attackType.values == a])["f1"]
                                  for a in sorted(te.attackType.unique())}
            comp[L][name] = r
            print("model", L, name, round(r["f1"], 4), round(r["auroc"], 4), flush=True)
        comp[L]["Rules"] = rules(tr, te, L)
        print("rules", L, round(comp[L]["Rules"]["f1"], 4), flush=True)
    json.dump(comp, open(os.path.join(OUT, "veremi_models.json"), "w"), indent=1)
    print("done", f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
