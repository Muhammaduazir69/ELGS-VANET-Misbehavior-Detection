#!/usr/bin/env python3
"""Extract identity-free features from one VeReMi run archive under several
linkability regimes (epoch length L).

The observer is the receiving vehicle (its own GPS log, type 2). A beacon's
link key is (sender, floor(sendTime / L)): L = 0 means no two beacons are
linkable (fully anonymous group signature), L = inf means a static identifier.
The feature definitions are the same as PpmdCommon.h::features() in the
simulator.

usage: veremi_extract.py <run.tgz> <out_dir> [--max-receivers N]
"""
import argparse, io, json, os, re, sys, tarfile
import numpy as np
import pandas as pd

LS = [0, 2, 5, 10, 20, 50, np.inf]
HIST_MAX = 5.0


def lname(L):
    return "inf" if np.isinf(L) else str(int(L))


def linked_features(df, L, r):
    """df sorted by rcvTime for one receiver; r is the path-loss-compensated
    RSSI. Returns dict of arrays."""
    n = len(df)
    out = {}
    if L == 0:
        out["rssi_drift"] = np.full(n, -999.0, np.float32)
        out["kin_mean"] = np.full(n, -1.0, np.float32)
        out["res_mean"] = r.astype(np.float32)
        for k in ("has_prev", "dt", "disp", "kin_resid", "accel", "head_dev", "impl_speed"):
            out[k] = np.full(n, 0.0 if k == "has_prev" else -1.0, np.float32)
        out["n_linked"] = np.zeros(n, np.float32)
        return out
    key = df["sender"].values.astype(np.int64) * 10_000_000
    if not np.isinf(L):
        key = key + np.floor(df["sendTime"].values / L).astype(np.int64)
    g = pd.Series(key).groupby(key)
    prev_idx = g.cumcount().values
    t, x, y = df["sendTime"].values, df["px"].values, df["py"].values
    vx, vy = df["vx"].values, df["vy"].values
    order = np.arange(n)
    prev_row = pd.Series(order).groupby(key).shift(1).values
    has = ~np.isnan(prev_row)
    pr = np.where(has, prev_row, 0).astype(np.int64)
    dt = t - t[pr]
    has &= (dt > 0) & (dt <= HIST_MAX)
    sp, sp0 = np.hypot(vx, vy), np.hypot(vx[pr], vy[pr])
    dx, dy = x - x[pr], y - y[pr]
    disp = np.hypot(dx, dy)
    with np.errstate(divide="ignore", invalid="ignore"):
        kin = np.abs(disp - 0.5 * (sp + sp0) * dt)
        acc = np.abs(sp - sp0) / dt
        cosv = (dx * vx + dy * vy) / (disp * sp)
        hd = np.where((disp > 0.5) & (sp > 0.5), np.arccos(np.clip(cosv, -1, 1)), -1.0)
        isp = disp / dt
    f = lambda a: np.where(has, a, -1.0).astype(np.float32)
    out.update(has_prev=has.astype(np.float32), dt=f(dt), disp=f(disp), kin_resid=f(kin), accel=f(acc),
               head_dev=f(hd), impl_speed=f(isp))
    out["n_linked"] = np.minimum(prev_idx, 1000).astype(np.float32)
    # long-memory features over the whole link history (PpmdCommon.h, out[13], out[14])
    kv = np.where(has, np.where(has, kin, 0.0), 0.0)
    cs = pd.Series(kv).groupby(key).cumsum().values
    cn = pd.Series(has.astype(np.int64)).groupby(key).cumsum().values
    out["kin_mean"] = np.where(cn > 0, cs / np.maximum(cn, 1), -1.0).astype(np.float32)
    out["res_mean"] = (pd.Series(r).groupby(key).cumsum().values / (prev_idx + 1)).astype(np.float32)
    # anchored drift of r over a stationary claim (PpmdCommon.h::stepAnchor):
    # anchor = mean of the first 5 residuals of the claim, ema = EWMA(0.1) of r
    stat = has & (np.where(has, disp, 1e9) < 0.5)
    seg = pd.Series((~stat).astype(np.int64)).groupby(key).cumsum().values
    drift = np.full(n, -999.0)
    idx = np.where(stat)[0]
    if len(idx):
        sub = pd.DataFrame({"k": key[idx], "s": seg[idx], "r": r[idx]})
        g = sub.groupby(["k", "s"]).r
        cnt = g.cumcount().values + 1
        cs = g.cumsum().values
        anc = pd.Series(np.where(cnt <= 5, cs / cnt, np.nan)).groupby([sub.k.values, sub.s.values]).ffill().values
        ema = g.transform(lambda x: x.ewm(alpha=0.1, adjust=False).mean()).values
        drift[idx] = ema - anc
    out["rssi_drift"] = drift.astype(np.float32)
    return out


def process(path, outdir, max_rx, seed=0):
    tf = tarfile.open(path)
    members = [m for m in tf.getmembers() if m.isfile()]
    sca = [m for m in members if m.name.endswith(".sca")][0]
    mm = re.search(r"AttackerType(\d+)-start=(\d+),([0-9.]+)-#(\d+)\.sca", os.path.basename(sca.name))
    atype, start, prob, rep = int(mm[1]), int(mm[2]), float(mm[3]), int(mm[4])
    gt = [json.loads(l) for l in tf.extractfile([m for m in members if m.name.endswith("GroundTruthJSONlog.json")][0])]
    traj = pd.DataFrame([(g["time"], g["sender"], g["attackerType"], g["pos"][0], g["pos"][1], g["spd"][0], g["spd"][1])
                         for g in gt], columns=["t", "sender", "gtType", "x", "y", "vx", "vy"]).astype(np.float32)
    traj["t"] = [g["time"] for g in gt]
    gt = pd.DataFrame([(g["messageID"], g["attackerType"], g["sender"], g["pos"][0], g["pos"][1]) for g in gt],
                      columns=["messageID", "gtType", "gtSender", "gx", "gy"]).drop_duplicates("messageID")
    logs = [m for m in members if re.search(r"JSONlog-\d+-\d+-A\d+\.json$", m.name)]
    rng = np.random.default_rng(seed + rep * 1000 + atype * 10 + start)
    if max_rx and len(logs) > max_rx:
        logs = list(rng.choice(logs, max_rx, replace=False))
    frames = []
    for m in logs:
        rx_vid, rx_mod, rx_att = map(int, re.search(r"JSONlog-(\d+)-(\d+)-A(\d+)\.json$", m.name).groups())
        own, msgs = [], []
        for line in tf.extractfile(m):
            j = json.loads(line)
            if j["type"] == 2:
                own.append((j["rcvTime"], j["pos"][0], j["pos"][1]))
            elif j["type"] == 3:
                msgs.append((j["rcvTime"], j["sendTime"], j["sender"], j["messageID"], j["pos"][0], j["pos"][1],
                             j["spd"][0], j["spd"][1], j["RSSI"]))
        if not msgs or not own:
            continue
        df = pd.DataFrame(msgs, columns=["rcvTime", "sendTime", "sender", "messageID", "px", "py", "vx", "vy", "rssi_lin"])
        df = df.sort_values("rcvTime").reset_index(drop=True)
        o = pd.DataFrame(own, columns=["rcvTime", "ox", "oy"]).sort_values("rcvTime")
        df = pd.merge_asof(df, o, on="rcvTime", direction="backward").dropna(subset=["ox"]).reset_index(drop=True)
        base = pd.DataFrame({
            "receiver": np.int32(rx_mod), "rx_attacker": np.int8(rx_att > 0),
            "sender": df["sender"].astype(np.int32), "messageID": df["messageID"].astype(np.int64),
            "t": df["sendTime"].astype(np.float64),
            "d_obs": np.hypot(df["px"] - df["ox"], df["py"] - df["oy"]).astype(np.float32),
            "rssi": (10 * np.log10(df["rssi_lin"].clip(lower=1e-30))).astype(np.float32),
            "speed": np.hypot(df["vx"], df["vy"]).astype(np.float32),
            # true-position columns let the tracking study use benign trajectories
            "px": df["px"].astype(np.float32), "py": df["py"].astype(np.float32),
            "vx": df["vx"].astype(np.float32), "vy": df["vy"].astype(np.float32),
        })
        base["rssi_res"] = (base["rssi"] + 20 * np.log10(np.maximum(base["d_obs"], 1.0))).astype(np.float32)
        for L in LS:
            for k, v in linked_features(df, L, base["rssi_res"].values.astype(np.float64)).items():
                base[f"{k}_L{lname(L)}"] = v
        frames.append(base)
    if not frames:
        return None
    out = pd.concat(frames, ignore_index=True)
    out = out.merge(gt[["messageID", "gtType", "gx", "gy"]], on="messageID", how="left")
    # label = falsified content: the claimed position differs from the sender's true position
    # (an eventual-stop attacker is benign until it freezes); 'sender_attacker' keeps the
    # VeReMi convention for reference
    out["sender_attacker"] = (out["gtType"].fillna(0) > 0).astype(np.int8)
    off = np.hypot(out["px"] - out["gx"], out["py"] - out["gy"]).fillna(0)
    out["label"] = ((out["sender_attacker"] == 1) & (off > 1.0)).astype(np.int8)
    out = out.drop(columns=["gx", "gy"])
    out["attackType"], out["start"], out["prob"], out["rep"] = np.int8(atype), np.int8(start), np.float32(prob), np.int8(rep)
    # beacons received by an attacker are still benign-or-malicious by their sender; keep all
    name = f"A{atype}_s{start}_p{prob}_r{rep}.pkl"
    out.to_pickle(os.path.join(outdir, name))
    # ground-truth beacon trajectories (true positions) for the tracking study
    os.makedirs(os.path.join(outdir, "traj"), exist_ok=True)
    traj.to_pickle(os.path.join(outdir, "traj", name))
    return name, len(out), int(out["label"].sum())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tgz"); ap.add_argument("out"); ap.add_argument("--max-receivers", type=int, default=40)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    print(process(a.tgz, a.out, a.max_receivers))
