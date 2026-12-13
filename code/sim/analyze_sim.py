#!/usr/bin/env python3
"""Per-run metrics for the S1/S2 campaigns from .sca and authority event logs.

Metric definitions (numerator / denominator) follow Section VII-D:
  filter_tpr  = RSU alarms on malicious beacons / malicious beacons that completed verification
  filter_fpr  = same for benign beacons
  evid_fpr    = benign beacons that counted as evidence / benign beacons processed
  exposure    = malicious beacons vehicles could accept via endorsement / malicious beacons heard
  coverage    = benign beacons endorsed / benign beacons heard by vehicles
  honest_open = honest vehicles opened by the LTA / honest vehicles registered
  revoked     = attackers revoked / attackers with onset <= 420 s
  delay       = revocation time - onset (onset = max(150 s, entry time)), revoked attackers only
usage: analyze_sim.py s1|s2
"""
import glob, json, os, re, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ATTACK_START, END = 150.0, 450.0


def parse_sca(path):
    sc, st = {}, {}
    cur = None
    with open(path) as f:
        for line in f:
            if line.startswith("scalar "):
                _, mod, name, val = line.split(None, 3)
                sc[(mod, name)] = float(val)
            elif line.startswith("statistic "):
                _, mod, name = line.split(None, 2); cur = (mod, name.strip()); st[cur] = {}
            elif line.startswith("field ") and cur is not None:
                _, k, v = line.split(); st[cur][k] = float(v)
    return sc, st


def wmean(st, suffix, modpat):
    n = s = 0.0
    for (mod, name), f in st.items():
        if name == suffix and re.search(modpat, mod) and f.get("count", 0) > 0:
            n += f["count"]; s += f["mean"] * f["count"]
    return s / n if n else float("nan"), n


def run_metrics(sca, events):
    sc, st = parse_sca(sca)
    tot = lambda pat, name: sum(v for (m, n), v in sc.items() if n == name and re.search(pat, m))
    R, V = r"rsu\[\d+\]\.appl", r"node\[\d+\]\.appl"
    m = {}
    for g in ("Benign", "False"):
        proc = tot(R, "alarm" + g) + tot(R, "accepted" + g)
        m[f"proc_{g}"] = proc
        m[f"alarm_{g}"] = tot(R, "alarm" + g) / proc if proc else np.nan
        m[f"evid_{g}"] = tot(R, "evidence" + g) / proc if proc else np.nan
        m[f"dropRevoked_{g}"] = tot(R, "dropRevoked" + g)
        m[f"dropStale_{g}"] = tot(R, "dropStale" + g)
        m[f"rsu_rx_{g}"] = tot(R, "rx" + g)
        m[f"dropNoCert_{g}"] = tot(R, "dropNoCert" + g)
    m["filter_tpr"], m["filter_fpr"], m["evid_fpr"] = m["alarm_False"], m["alarm_Benign"], m["evid_Benign"]
    # blocked at the RSU by either mechanism (withheld by the detector or dropped as revoked),
    # over all beacons the RSUs received in the measured window
    for g in ("Benign", "False"):
        m[f"blocked_{g}"] = (tot(R, "alarm" + g) + m[f"dropRevoked_{g}"]) / max(m[f"rsu_rx_{g}"], 1)
    m["nocert_share"] = m["dropNoCert_Benign"] / max(m["rsu_rx_Benign"], 1)
    m["stale_share"] = (m["dropStale_Benign"] + m["dropStale_False"]) / max(m["rsu_rx_Benign"] + m["rsu_rx_False"], 1)
    m["exposure"] = tot(V, "endorsedFalse") / max(tot(V, "rxFalse"), 1)
    m["coverage"] = tot(V, "endorsedBenign") / max(tot(V, "rxBenign"), 1)
    m["endorse_lat_ms"], _ = wmean(st, "endorseLatency", V); m["endorse_lat_ms"] *= 1e3
    m["queue_ms"], _ = wmean(st, "queueDelay", R); m["queue_ms"] *= 1e3
    qmax = [f.get("max", np.nan) for (mod, n), f in st.items() if n == "queueDelay" and re.search(R, mod)]
    m["queue_max_ms"] = np.nanmax(qmax) * 1e3 if qmax else np.nan
    m["busy"] = np.mean([v for (mm, n), v in sc.items() if n == "channelBusy:timeavg" and re.search(r"node\[\d+\]\.nic", mm)])
    m["util"] = np.mean([v for (mm, n), v in sc.items() if n == "utilization" and re.search(R, mm)])
    m["endorse_kbps"] = tot(R, "endorseBytes") * 8 / 1e3 / END / 6
    m["false_rev_hits"] = tot(R, "falseRevocationHits")
    m["max_filter"] = max([v for (mm, n), v in sc.items() if n == "maxFilterEntries" and re.search(R, mm)] or [np.nan])
    m["max_chunks"] = max([v for (mm, n), v in sc.items() if n == "maxChunks" and re.search(R, mm)] or [np.nan])
    m["vehicles"] = sum(1 for (mm, n) in sc if n == "txBeacons" and re.search(V, mm))
    m["tx_beacons"] = tot(V, "txBeacons")
    A = "authority"
    m["members"] = sc.get(("PpmdNetwork." + A, "members"), np.nan)
    m["openings"] = sc.get(("PpmdNetwork." + A, "openings"), np.nan)
    m["openings_benign"] = sc.get(("PpmdNetwork." + A, "openingsBenign"), np.nan)
    ev = pd.read_csv(events, names=["event", "t", "vehicle", "attack", "a", "b"], skiprows=1)
    mem = ev[ev.event == "member"].rename(columns={"t": "reg", "a": "opened", "b": "revoked"})
    mem = mem.astype({"vehicle": int, "attack": int, "reg": float, "opened": float, "revoked": float})
    hon, atk = mem[mem.attack == 0], mem[mem.attack != 0].copy()
    m["honest"] = len(hon); m["honest_opened"] = int((hon.opened >= 0).sum())
    m["honest_open"] = m["honest_opened"] / max(len(hon), 1)
    m["honest_revoked"] = int((hon.revoked >= 0).sum())
    atk["onset"] = np.maximum(ATTACK_START, atk.reg)
    atk = atk[atk.onset <= 420]
    m["attackers_late"] = int((mem.attack != 0).sum()) - len(atk)   # onset after 420 s: excluded
    m["attackers"] = len(atk); m["revoked_n"] = int((atk.revoked >= 0).sum())
    m["revoked"] = m["revoked_n"] / max(len(atk), 1)
    d = (atk.revoked - atk.onset)[atk.revoked >= 0]
    m["delay_med_s"] = float(d.median()) if len(d) else np.nan
    m["delay_mean_s"] = float(d.mean()) if len(d) else np.nan
    per = {}
    for a, g in atk.groupby("attack"):
        per[int(a)] = (int((g.revoked >= 0).sum()), len(g), list((g.revoked - g.onset)[g.revoked >= 0]))
    m["per_attack"] = per
    return m


def ci(x):
    x = np.asarray([v for v in x if not np.isnan(v)])
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan), np.nan
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean()), float(h)


def main():
    camp = sys.argv[1] if len(sys.argv) > 1 else "s1"
    res = os.path.join(HERE, "results", camp)
    rows = []
    for done in sorted(glob.glob(os.path.join(res, "*.done"))):
        name = os.path.basename(done)[:-5]
        sca, evf = os.path.join(res, name + ".sca"), os.path.join(res, name + ".events.csv")
        m = run_metrics(sca, evf)
        parts = name.split("_")
        m["run"] = name; m["scheme"] = parts[1]; m["seed"] = int(parts[-1][1:])
        if camp in ("s1", "abl", "op", "urban"):
            m["afrac"] = int(parts[2][1:]) / 100
        else:
            m["density"] = parts[2]; m["cores"] = int(parts[3][1:]); m["afrac"] = 0.1
        rows.append(m)
    df = pd.DataFrame(rows)
    out = os.path.join(HERE, "..", "..", "data", f"sim_{camp}_runs.pkl")
    df.to_pickle(out)
    keys = ["blocked_False", "blocked_Benign", "filter_tpr", "filter_fpr", "evid_fpr", "exposure", "coverage", "honest_open", "honest_opened",
            "revoked", "delay_med_s", "endorse_lat_ms", "queue_ms", "util", "stale_share", "vehicles"]
    grp = ["scheme", "afrac"] if camp in ("s1", "abl", "op", "urban") else ["scheme", "density", "cores"]
    summ = df.groupby(grp)[keys].agg(lambda s: "%.4g +- %.2g" % ci(s.values))
    print(summ.to_string())


if __name__ == "__main__":
    main()
