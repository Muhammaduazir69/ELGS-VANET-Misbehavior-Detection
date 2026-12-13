#!/usr/bin/env python3
"""Single source of truth for the manuscript: reads data/*.json|pkl|csv and writes
  manuscript/generated/numbers.tex   (every number quoted in the text)
  manuscript/generated/tab_*.tex     (result tables)
  manuscript/figures/fig_*.pdf       (result figures)
Run after all campaigns: python3 code/figs/make_results.py
"""
import json, os, re, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA, GEN, FIG = (os.path.join(ROOT, p) for p in ("data", "manuscript/generated", "manuscript/figures"))
os.makedirs(GEN, exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "pdf.fonttype": 42,
                     "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e3e3e0", "grid.linewidth": 0.6, "lines.linewidth": 1.6})
# categorical slots (validated: dataviz validate_palette, light mode, all checks pass)
COL = {"ELGS": "#2a78d6", "PKI": "#eb6834", "GS": "#1baf7a", "noMBD": "#8a8a85"}
MRK = {"ELGS": "o", "PKI": "s", "GS": "^", "noMBD": "x"}
INK2 = "#52514e"
N = {}


WORDS = {0: "Zero", 1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 8: "Eight", 10: "Ten", 16: "Sixteen", 20: "Twenty",
         30: "Thirty", 32: "ThirtyTwo", 50: "Fifty", 60: "Sixty", 100: "Hundred", 120: "OneTwenty"}


def num(name, val, fmt="{:.3f}"):
    import re
    name = re.sub(r"\d+", lambda m_: WORDS[int(m_.group())], name)   # LaTeX macro names cannot hold digits
    N[name] = fmt.format(val) if not isinstance(val, str) else val


def ci(x):
    x = np.asarray([v for v in x if not np.isnan(v)], float)
    if len(x) < 2:
        return float(x.mean()) if len(x) else np.nan, 0.0
    return float(x.mean()), float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))



def eqno(label):
    """Equation number of a LaTeX label, read from the last compile (main.aux)."""
    aux = os.path.join(ROOT, "manuscript", "main.aux")
    m = re.search(r"\\newlabel\{" + re.escape(label) + r"\}\{\{(\d+)\}", open(aux).read()) if os.path.exists(aux) else None
    return m.group(1) if m else "?"

def wilson(k, n, z=1.96):
    """Wilson score interval (in %) for k successes out of n."""
    if n == 0:
        return np.nan, np.nan, np.nan
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p * 100, max(0, c - h) * 100, min(1, c + h) * 100


def paired(df, a, b, key):
    """Wilcoxon signed-rank test over runs matched by (seed, attacker probability)."""
    A = df[df.scheme == a].set_index(["seed", "afrac"])[key]; B = df[df.scheme == b].set_index(["seed", "afrac"])[key]
    j = A.index.intersection(B.index)
    if len(j) < 5 or np.allclose(A[j].values, B[j].values):
        return np.nan, len(j)
    return float(stats.wilcoxon(A[j].values, B[j].values).pvalue), len(j)


def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".pdf")); fig.savefig(os.path.join(FIG, name + ".png"), dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------- crypto
def crypto():
    d = json.load(open(os.path.join(DATA, "crypto_bench.json")))
    m = lambda k: d[k]["median"]; iq = lambda k: (d[k]["q25"], d[k]["q75"])
    num("NumCryptoTests", d["tests_total"], "{:d}")
    num("NumSigBytes", d["elgs_sig_bytes"], "{:d}"); num("NumBbsSigBytes", d["elgs_sig_bytes"] - 48, "{:d}")
    num("NumBenchReps", d["reps"], "{:,}"); num("NumElgsSign", m("elgs_sign") / 1e3, "{:.2f}")
    # verification capacity of one RSU core under ELGS with epoch certificates (L = 30 s): five
    # ECDSA checks per vehicle and second plus one epoch certificate per vehicle and epoch
    per_veh = 5 * m("ecdsa_verify") + m("epoch_cert_verify") / 30
    num("NumCapVeh", 1e6 / per_veh, "{:,.0f}"); num("NumCapCore", 5e6 / per_veh, "{:,.0f}")
    # PKI: five ECDSA checks per vehicle and second plus one certificate check per 60 s pseudonym
    num("NumCapVehPKI", 1e6 / (5 * m("ecdsa_verify") + m("ecdsa_verify") / 60), "{:,.0f}")
    num("NumCapVehOld", 1e6 / m("elgs_verify") / 5, "{:.0f}")
    num("NumCertSign", m("epoch_cert_sign") / 1e3, "{:.2f}"); num("NumCertVerify", m("epoch_cert_verify") / 1e3, "{:.2f}")
    num("NumEcdsaSign", m("ecdsa_sign"), "{:.1f}"); num("NumKeygen", m("ecdsa_keygen"), "{:.1f}")
    num("NumEpochCertBytes", d["epoch_cert_bytes"]["median"], "{:.0f}")
    sys.path.insert(0, os.path.join(ROOT, "code", "sim")); from run_campaign import SEC_BYTES
    for sch in ("PKI", "ELGS", "GS"):
        dg, ct = SEC_BYTES[sch]
        num(f"NumFrame{sch}Digest", dg, "{:d}"); num(f"NumFrame{sch}Cert", ct, "{:d}"); num(f"NumFrame{sch}Avg", (4 * dg + ct) / 5, "{:.0f}")
    avg = {sch: (4 * SEC_BYTES[sch][0] + SEC_BYTES[sch][1]) / 5 for sch in SEC_BYTES}
    # whole frame (96-byte body plus security overhead), ELGS relative to PKI and GS
    num("NumFrameExcessPKI", ((96 + avg["ELGS"]) / (96 + avg["PKI"]) - 1) * 100, "{:.0f}")
    num("NumFrameSaveGS", (1 - (96 + avg["ELGS"]) / (96 + avg["GS"])) * 100, "{:.0f}")
    num("NumElgsVerify", m("elgs_verify") / 1e3, "{:.2f}"); num("NumBbsVerify", m("bbs_verify") / 1e3, "{:.2f}")
    num("NumEcdsaVerify", m("ecdsa_verify"), "{:.1f}"); num("NumPairing", m("pairing"), "{:.0f}")
    num("NumCfLookup", m("cf_lookup_100000") * 1e3, "{:.0f}"); num("NumCfFpr", d["cf_fpr_100000"]["median"] * 1e5, "{:.1f}")
    num("NumVlrThousand", m("vlr_check_1000") / 1e3, "{:.0f}"); num("NumVlrOne", m("vlr_check_1") / 1e3, "{:.2f}")
    num("NumVerifyRatio", m("elgs_verify") / m("ecdsa_verify"), "{:.0f}")
    num("NumTagOverhead", (m("elgs_verify") / m("bbs_verify") - 1) * 100, "{:.0f}")
    rows = [("Epoch certificate sign (ELGS)", "OBU", "epoch_cert_sign"), ("Epoch certificate verify (ELGS)", "RSU", "epoch_cert_verify"),
            ("ECDSA key generation, per epoch", "OBU", "ecdsa_keygen"),
            ("BBS04 sign (GS)", "OBU", "bbs_sign"), ("BBS04 verify (GS)", "RSU", "bbs_verify"),
            ("Open", "LTA", "elgs_open"), ("Future tag $H_{\\mathbb{G}}(e')^{x_i}$", "LTA", "lta_future_tag"),
            ("Pairing", "--", "pairing"), ("ECDSA P-256 sign, per beacon", "OBU", "ecdsa_sign"),
            ("ECDSA P-256 verify, per beacon", "RSU", "ecdsa_verify"), ("Cuckoo lookup ($10^5$ tags)", "RSU", "cf_lookup_100000"),
            ("Cuckoo insert", "RSU", "cf_insert_100000"), ("VLR check, 1 revoked", "RSU", "vlr_check_1"), ("VLR check, 100 revoked", "RSU", "vlr_check_100"),
            ("VLR check, 1000 revoked", "RSU", "vlr_check_1000"), ("Cuckoo check, 1000 revoked", "RSU", "cf_check_1000"),
            ("Merkle tree, 64 leaves", "RSU", "merkle_build_64"), ("Merkle path check, 64 leaves", "OBU", "merkle_verify_64"),
            ("SHA-256, 64 B", "OBU", "sha256_64B")]
    with open(os.path.join(GEN, "tab_crypto.tex"), "w") as f:
        f.write("\\begin{tabular}{@{}lp{1.0cm}rr@{}}\n\\toprule\nOperation & Where & Median & IQR \\\\\n\\midrule\n")
        for lab, who, k in rows:
            v = m(k); a, b = iq(k)
            sc_, un = (1e3, "ms") if v >= 1000 else (1.0, "$\\mu$s")
            f.write(f"{lab} & {who} & {v/sc_:.2f}~{un} & {a/sc_:.2f}--{b/sc_:.2f} \\\\\n")
        rfc = json.load(open(os.path.join(DATA, "sim_detector.json")))["ELGS"]["cost_us"]
        f.write(f"RF inference, 60 trees & RSU & {rfc:.2f}~$\\mu$s & -- \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    # Fig: revocation check cost vs list size (measured)
    Ns = [1, 10, 100, 1000]
    fig, ax = plt.subplots(figsize=(3.4, 2.1))
    ax.plot(Ns, [m(f"vlr_check_{n}") for n in Ns], marker=MRK["GS"], color=COL["GS"], label="VLR (GS): one pairing per entry")
    ax.plot(Ns, [m(f"cf_check_{n}") for n in Ns], marker=MRK["ELGS"], color=COL["ELGS"], label="Cuckoo filter on epoch tags (ELGS)")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Revoked members in list")
    ax.set_ylabel("Revocation check per beacon ($\\mu$s)"); ax.legend(frameon=False, loc="center right")
    fig.tight_layout(pad=0.3); save(fig, "fig_revcost")
    return d


# ---------------------------------------------------------------- VeReMi
ATK = {1: "Const. pos.", 2: "Const. offset", 4: "Random pos.", 8: "Random offset", 16: "Eventual stop"}


def veremi():
    T = json.load(open(os.path.join(DATA, "veremi_tradeoff.json")))
    tr, sm = T["tradeoff"], T["summary"]
    num("NumVrRows", sm["rows"], "{:,}"); num("NumVrTrain", sm["train_rows"], "{:,}")
    for L, key in (("0", "zero"), ("10", "ten"), ("inf", "inf"), ("2", "two"), ("30", None)):
        if L in tr and key:
            num(f"VrF{key}", tr[L]["f1"]); num(f"VrFpr{key}", tr[L]["fpr"] * 100, "{:.2f}")
            num(f"VrRec{key}", tr[L]["rec"]); num(f"VrAuc{key}", tr[L]["auroc"])
            lo, hi = tr[L]["f1_ci"]; num(f"VrFci{key}", f"[{lo:.3f}, {hi:.3f}]")
    num("VrGainTen", (tr["10"]["f1"] - tr["0"]["f1"]) / (tr["inf"]["f1"] - tr["0"]["f1"]) * 100, "{:.0f}")
    Ls = ["0", "2", "5", "10", "20", "50", "inf"]; xs = [0, 2, 5, 10, 20, 50, 100]
    fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.3), gridspec_kw=dict(width_ratios=[1, 1]))
    f1 = [tr[L]["f1"] for L in Ls]; lo = [tr[L]["f1_ci"][0] for L in Ls]; hi = [tr[L]["f1_ci"][1] for L in Ls]
    ax = axs[0]
    ax.fill_between(xs, lo, hi, color=COL["ELGS"], alpha=0.18, lw=0)
    ax.plot(xs, f1, marker="o", color=COL["ELGS"], label="F1 (95% CI over test runs)")
    ax2c = [tr[L]["rec"] for L in Ls]
    ax.plot(xs, ax2c, marker="s", color=COL["PKI"], label="Recall")
    ax.plot(xs, [tr[L]["prec"] for L in Ls], marker="^", color=COL["GS"], label="Precision")
    ax.set_xscale("symlog", linthresh=2); ax.set_xticks(xs); ax.set_xticklabels(["0", "2", "5", "10", "20", "50", "$\\infty$"])
    ax.set_xlabel("Linkability window $L$ (s)"); ax.set_ylabel("Score"); ax.set_ylim(0.56, 1.01)
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.0, 0.0), fontsize=6.3)
    ax.set_title("(a) VeReMi, all attacks", fontsize=8)
    ax = axs[1]
    shades = ["#9ec5f0", "#5f9fe6", "#2a78d6", "#1d58a3", "#103a70"]
    for (a, nm), c, mk in zip(ATK.items(), shades, ["o", "s", "^", "D", "v"]):
        ax.plot(xs, [tr[L]["per_attack_rec"][str(a)] for L in Ls], marker=mk, color=c, label=f"Type {a}: {nm}")
    ax.set_xscale("symlog", linthresh=2); ax.set_xticks(xs); ax.set_xticklabels(["0", "2", "5", "10", "20", "50", "$\\infty$"])
    ax.set_xlabel("Linkability window $L$ (s)"); ax.set_ylabel("Recall")
    ax.legend(frameon=False, fontsize=6.3, loc="center left", bbox_to_anchor=(1.0, 0.5))
    ax.set_title("(b) Recall per attack type", fontsize=8)
    fig.tight_layout(pad=0.3, w_pad=1.2); save(fig, "fig_tradeoff")
    for a in ATK:
        num(f"VrRecZeroT{a}", tr["0"]["per_attack_rec"][str(a)]); num(f"VrRecTenT{a}", tr["10"]["per_attack_rec"][str(a)])
    # classifier table
    C = json.load(open(os.path.join(DATA, "veremi_models.json")))
    order = ["Rules", "NB", "LR", "kNN", "DT", "MLP", "HGB", "RF"]
    names = {"Rules": "Plausibility rules~\\cite{kamel2020f2md}", "NB": "Naive Bayes", "LR": "Logistic regression",
             "kNN": "$k$-NN ($k=5$)", "DT": "Decision tree", "MLP": "MLP (64-32)", "HGB": "Hist. gradient boosting",
             "RF": "Random forest~\\cite{breiman2001rf}"}
    with open(os.path.join(GEN, "tab_models.tex"), "w") as f:
        f.write("\\begin{tabular}{@{}lccccccc@{}}\n\\toprule\n& \\multicolumn{2}{c}{$L=0$} & \\multicolumn{2}{c}{$L=10$ s} "
                "& \\multicolumn{2}{c}{$L=\\infty$} & \\\\\n\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\n"
                "Detector & F1 & FPR & F1 & FPR & F1 & FPR & AUROC \\\\\n\\midrule\n")
        for mname in order:
            cells = []
            for L in ("0", "10", "inf"):
                r = C[L][mname]
                cells += [f"{r['f1']:.3f}", f"{r['fpr']*100:.2f}"]
            auc = C["10"][mname].get("auroc", float("nan"))
            cells.append("--" if mname == "Rules" or np.isnan(auc) else f"{auc:.3f}")
            f.write(names[mname] + " & " + " & ".join(cells) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    best0 = max(order, key=lambda k: C["0"][k]["f1"]); best10 = max(order, key=lambda k: C["10"][k]["f1"])
    num("VrBestZero", best0, "{}"); num("VrBestTen", best10, "{}")
    num("VrRulesTen", C["10"]["Rules"]["f1"]); num("VrRulesZero", C["0"]["Rules"]["f1"])
    num("VrRfGap", max(max(C[L][k]["f1"] for k in order) - C[L]["RF"]["f1"] for L in ("0", "10", "inf")), "{:.3f}")
    return T


# ---------------------------------------------------------------- privacy
def privacy():
    h = json.load(open(os.path.join(DATA, "handle_tracking.json")))
    num("NumTrackELGS", h["ELGS"]["success"] * 100, "{:.1f}"); num("NumTrackPKI", h["PKI"]["success"] * 100, "{:.1f}")
    num("NumTrackELGSn", h["ELGS"]["changes"], "{:,}"); num("NumTrackPKIn", h["PKI"]["changes"], "{:,}")
    V = pd.read_csv(os.path.join(DATA, "veremi_tracking.csv"))
    S = V.groupby(["start", "L", "sync", "sigma"])[["hit", "tot"]].sum(); S["succ"] = S.hit / S.tot * 100
    for start, nm in ((3, "Low"), (5, "Med"), (7, "High")):
        for sync, sn in ((True, "Sync"), (False, "Async")):
            num(f"Trk{nm}{sn}", S.loc[(start, 10, sync, 5.0), "succ"], "{:.1f}")
            num(f"TrkClean{nm}{sn}", S.loc[(start, 10, sync, 0.0), "succ"], "{:.1f}")
    with open(os.path.join(GEN, "tab_tracking.tex"), "w") as f:
        f.write("\\begin{tabular}{@{}llccccc@{}}\n\\toprule\n& & \\multicolumn{5}{c}{Handle lifetime $L$ (s)} \\\\\n"
                "\\cmidrule(lr){3-7}\nDensity & Handle change & 2 & 5 & 10 & 20 & 50 \\\\\n\\midrule\n")
        for start, nm in ((3, "Low"), (5, "Medium"), (7, "High")):
            for sync, sn in ((False, "independent"), (True, "synchronized")):
                cells = [f"{S.loc[(start, L, sync, 5.0), 'succ']:.1f}" for L in (2, 5, 10, 20, 50)]
                f.write(f"{nm if not sync else ''} & {sn} & " + " & ".join(cells) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    gpath = os.path.join(DATA, "gap_linkability.csv")
    if os.path.exists(gpath):
        G = pd.read_csv(gpath)
        num("NumGaps", len(G), "{:,}"); num("NumGapMed", G.g.median(), "{:.1f}")
        Ls = [5, 10, 30, 60, 120]
        meas = [G[f"epoch{L}"].mean() for L in Ls]; pred = [G[f"model{L}"].mean() for L in Ls]
        num("NumGapMaxErr", max(abs(a - b) for a, b in zip(meas, pred)), "{:.3f}")
        num("NumGapPseudo", G.pseudonym60.mean() * 100, "{:.1f}"); num("NumGapTen", G.epoch10.mean() * 100, "{:.1f}")
        num("NumGapThirty", G.epoch30.mean() * 100, "{:.1f}")
        long = G[G.g >= 30]
        num("NumGapLongN", len(long), "{:d}"); num("NumGapLongPseudo", long.pseudonym60.mean() * 100, "{:.0f}")
        num("NumGapLongEpoch", long.epoch30.mean() * 100, "{:.0f}")
        return G, Ls, meas, pred
    return None


# ---------------------------------------------------------------- S1
def s1(G=None):
    df = pd.read_pickle(os.path.join(DATA, "sim_s1_runs.pkl"))
    det = json.load(open(os.path.join(DATA, "sim_detector.json")))
    num("NumAlpha", f"10^{{{int(np.log10(det['ELGS']['alpha']))}}}")
    num("NumAlphaPKI", f"10^{{{int(np.log10(det['PKI']['alpha']))}}}")
    for sch in ("ELGS", "PKI"):
        d_ = det[sch]; up = np.log(0.99 / d_["alpha"])
        for k_, (a_, b_) in (("Move", (d_["tpr"], d_["fpr"])), ("Stat", (d_["tpr_stat"], d_["fpr_stat"]))):
            num(f"NAlarm{sch}{k_}", int(np.ceil(up / np.log(a_ / b_))), "{:d}")
    num("NumRfCost", det["ELGS"]["cost_us"], "{:.1f}")
    for sch in ("ELGS", "PKI", "GS"):
        num(f"Ho{sch}Tpr", det[sch]["heldout_tpr"]); num(f"Ho{sch}Fpr", det[sch]["heldout_fpr"] * 100, "{:.2f}")
        num(f"Ho{sch}StatFpr", det[sch]["heldout_stat_fpr"] * 100, "{:.2f}")
        num(f"Ho{sch}MoveFpr", det[sch]["heldout_move_fpr"] * 100, "{:.3f}")
    main = df[df.scheme.isin(["PKI", "GS", "ELGS"])]
    num("NumSOneVeh", main.vehicles.mean(), "{:.0f}")
    sys.path.append("/usr/local/share/sumo/tools"); import sumolib
    net = sumolib.net.readNet(os.path.join(ROOT, "code", "sim", "sumo", "jubail_dt.net.xml"))
    num("NumRoadKm", sum(e.getLength() for e in net.getEdges()) / 1000, "{:.1f}")
    num("NumCoverage", main[main.scheme == "ELGS"].coverage.mean() * 100, "{:.1f}")
    rows = []
    order = [("PKI", "PKI (1609.2 pseudonyms)"), ("GS", "GS (BBS04, open on alarm)"), ("ELGS", "\\textbf{ELGS} ($L=30$ s)")]
    keys = [("filter_tpr", 100, "{:.1f}"), ("blocked_False", 100, "{:.1f}"), ("blocked_Benign", 100, "{:.2f}"),
            ("exposure", 100, "{:.2f}"), ("OPEN", 100, "{:.2f}"), ("revoked", 100, "{:.1f}"),
            ("delay_med_s", 1, "{:.2f}"), ("coverage", 100, "{:.1f}")]
    with open(os.path.join(GEN, "tab_s1.tex"), "w") as f:
        f.write("\\begin{tabular}{@{}cl cccccccc@{}}\n\\toprule\n"
                "Att. & Scheme & Filter & Blocked & Blocked & Exposure & Opened & Revoked & Delay & Coverage \\\\\n"
                "prob. & & TPR (\\%) & mal. (\\%) & ben. (\\%) & (\\%) & (\\%, Wilson CI) & (\\%) & (s) & (\\%) \\\\\n\\midrule\n")
        for af in (0.1, 0.2, 0.3):
            first = True
            for sch, lab in order:
                g = main[(main.scheme == sch) & (main.afrac == af)]
                cells = []
                for k, sc, fm in keys:
                    if k == "OPEN":
                        p_, lo_, hi_ = wilson(g.honest_opened.sum(), g.honest.sum())
                        cells.append(fm.format(p_) + "{\\tiny\\,[" + fm.format(lo_) + ", " + fm.format(hi_) + "]}")
                        continue
                    mu, h = ci(g[k].values * sc)
                    cells.append(fm.format(mu) + "{\\tiny$\\pm$" + fm.format(h) + "}")
                pre = f"\\multirow{{3}}{{*}}{{{af:.1f}}}" if first else ""
                f.write(f"{pre} & {lab} & " + " & ".join(cells) + " \\\\\n"); first = False
            if af != 0.3:
                f.write("\\midrule\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    agg = main.groupby("scheme")
    for sch in ("ELGS", "PKI", "GS"):
        g = main[main.scheme == sch]
        p_, lo_, hi_ = wilson(g.honest_opened.sum(), g.honest.sum())
        num(f"SoneOpen{sch}", p_, "{:.2f}"); num(f"SoneOpenLo{sch}", lo_, "{:.2f}"); num(f"SoneOpenHi{sch}", hi_, "{:.2f}")
        num(f"SoneHonRev{sch}", g.honest_revoked.sum(), "{:d}")
        num(f"SoneUnrev{sch}", int((g.attackers - g.revoked_n).sum()), "{:d}")
        num(f"SoneAtk{sch}", int(g.attackers.sum()), "{:d}"); num(f"SoneLate{sch}", int(g.attackers_late.sum()), "{:d}")
        num(f"SoneMaxFilter{sch}", g.max_filter.max(), "{:.0f}"); num(f"SoneMaxChunks{sch}", g.max_chunks.max(), "{:.0f}")
        num(f"SoneOpenN{sch}", g.honest_opened.sum(), "{:d}")
        num(f"SoneHonestN{sch}", g.honest.sum(), "{:,}")
        num(f"SoneRev{sch}", g.revoked.mean() * 100, "{:.1f}")
        num(f"SoneExp{sch}", g.exposure.mean() * 100, "{:.2f}")
        num(f"SoneTpr{sch}", g.filter_tpr.mean() * 100, "{:.1f}")
        num(f"SoneBlk{sch}", g.blocked_False.mean() * 100, "{:.1f}")
        num(f"SoneBlkBen{sch}", g.blocked_Benign.mean() * 100, "{:.2f}")
        num(f"SoneQueue{sch}", g.queue_ms.mean(), "{:.1f}")
        num(f"SoneStale{sch}", g.stale_share.mean() * 100, "{:.1f}")
        num(f"SoneUtil{sch}", g.util.mean() * 100, "{:.1f}")
        num(f"SoneFpr{sch}", g.filter_fpr.mean() * 100, "{:.2f}")
        num(f"SoneDelay{sch}", g.delay_med_s.median(), "{:.2f}")
        num(f"SoneLat{sch}", g.endorse_lat_ms.mean(), "{:.1f}")
        num(f"SoneCov{sch}", g.coverage.mean() * 100, "{:.1f}")
    for key, nm in (("blocked_Benign", "Blk"), ("honest_open", "Open"), ("filter_fpr", "Fpr"), ("coverage", "Cov"),
                    ("exposure", "Exp"), ("delay_med_s", "Delay")):
        fp = lambda v: "<0.001" if v < 0.001 else f"={v:.3f}"     # used as $p\Pair...$
        pv_, n_ = paired(main, "ELGS", "PKI", key); num(f"PairP{nm}", fp(pv_)); num("PairN", n_, "{:d}")
        pv_, n_ = paired(main, "ELGS", "GS", key); num(f"PairGsP{nm}", fp(pv_))
    pad = df[df.scheme == "PKI-pad"]
    if len(pad):
        num("SoneCovPad", pad.coverage.mean() * 100, "{:.1f}")
        num("SoneNoCertPad", pad.nocert_share.mean() * 100, "{:.1f}")
    for sch in ("PKI", "ELGS"):   # benign receptions dropped because the certificate was not yet received
        num(f"SoneNoCert{sch}", main[(main.scheme == sch) & (main.afrac == 0.2)].nocert_share.mean() * 100, "{:.1f}")
        num("SoneCovPKIaTwenty", main[(main.scheme == "PKI") & (main.afrac == 0.2)].coverage.mean() * 100, "{:.1f}")
        num("SoneCovGSaTwenty", main[(main.scheme == "GS") & (main.afrac == 0.2)].coverage.mean() * 100, "{:.1f}")
        num("SoneCovELGSaTwenty", main[(main.scheme == "ELGS") & (main.afrac == 0.2)].coverage.mean() * 100, "{:.1f}")
    num("GsTauE", det["GS"]["tau_evid"], "{:.3g}")
    ctl = df[df.scheme == "ELGS-noMBD"]
    if len(ctl):
        num("SoneExpNoMBD", ctl.exposure.mean() * 100, "{:.1f}")
        num("SoneCovNoMBD", ctl.coverage.mean() * 100, "{:.1f}")
    # per attack type revocation (pooled over seeds and attacker fractions)
    types = [1, 2, 4, 8, 16, 32]
    for sch in ("PKI", "GS", "ELGS"):
        g = main[main.scheme == sch]
        for t in types:
            rv = sum(p[t][0] for p in g.per_attack if t in p); tot = sum(p[t][1] for p in g.per_attack if t in p)
            num(f"SoneRev{'' if sch == 'ELGS' else sch}T{t}", rv / tot * 100 if tot else np.nan, "{:.1f}")
    allrev = [main[main.scheme == s_].per_attack for s_ in ("PKI", "GS", "ELGS")]
    mins = [min(sum(p[t][0] for p in pa if t in p) / max(sum(p[t][1] for p in pa if t in p), 1) for t in types) for pa in allrev]
    num("SoneRevTypeMin", min(mins) * 100, "{:.1f}")
    # operating curves: every gate setting at attacker probability 0.2; runs of the same setting
    # (calibrated S1 runs, seeds 1-5, and operating-curve runs, seeds 1-15) are pooled
    frames = {}
    base = {"ELGS": det["ELGS"]["alpha"], "PKI": det["PKI"]["alpha"], "GS": det["GS"]["tau_evid"]}
    sys.path.insert(0, os.path.join(ROOT, "code", "ml")); import grids
    def snap(sch, v):
        g_ = grids.TAU_GRID if sch == "GS" else grids.ALPHA_GRID
        return min(g_, key=lambda x_: abs(np.log(x_) - np.log(v)))
    calv = {sch: snap(sch, base[sch]) for sch in base}
    strictv = {sch: snap(sch, grids.stricter(sch, det[sch])) for sch in base}
    def nalarm(sch, a):
        return grids.alarms(det[sch], a)
    for sch in ("PKI", "GS", "ELGS"):
        frames.setdefault((sch, calv[sch]), []).append(main[(main.scheme == sch) & (main.afrac == 0.2)])
    opp = os.path.join(DATA, "sim_op_runs.pkl")
    if os.path.exists(opp):
        O = pd.read_pickle(opp)
        for scheme in O.scheme.unique():
            sch, tag = scheme.split("-")
            val = 10 ** (-int(tag[1:])) if tag[0] == "a" else int(tag[1:]) / 1000
            frames.setdefault((sch, snap(sch, val)), []).append(O[O.scheme == scheme])
    rng = np.random.default_rng(3)
    def boot(g, key, stat):
        v = g[key].values; b = [stat(v[rng.integers(0, len(v), len(v))]) for _ in range(2000)]
        return np.percentile(b, 2.5), np.percentile(b, 97.5)
    rows, pooled, seen = [], {}, {}
    for (sch, val), fr in sorted(frames.items(), key=lambda kv: (kv[0][0], -kv[0][1] if kv[0][0] != "GS" else kv[0][1])):
        g = pd.concat(fr).drop_duplicates("seed"); pooled[(sch, val)] = g
        rule = nalarm(sch, val) if sch != "GS" else val
        dup = (sch, rule) in seen and val not in (calv[sch], strictv[sch])
        seen.setdefault((sch, rule), val)
        p_, lo_, hi_ = wilson(g.honest_opened.sum(), g.honest.sum())
        elo, ehi = boot(g, "exposure", np.mean); dlo, dhi = boot(g, "delay_med_s", np.median)
        rows.append(dict(sch=sch, val=val, open=p_, lo=lo_, hi=hi_, exp=g.exposure.mean() * 100,
                         elo=elo * 100, ehi=ehi * 100, delay=g.delay_med_s.median(), dlo=dlo, dhi=dhi,
                         rev=g.revoked.mean() * 100, n=len(g), dup=dup,
                         lvl="Cal" if val == calv[sch] else ("Strict" if val == strictv[sch] else "")))
    num("NumDupSettings", sum(r["dup"] for r in rows), "{:d}")
    # paired tests at the calibrated and at the stricter gates (same seeds, Wilcoxon signed-rank)
    def pair(a, b, key):
        A = pooled[a].set_index("seed")[key]; B = pooled[b].set_index("seed")[key]; j = A.index.intersection(B.index)
        return float(stats.wilcoxon(A[j].values, B[j].values).pvalue), len(j)
    fp = lambda v: "<0.001" if v < 0.001 else f"={v:.3f}"
    for lvl, vv in (("Cal", calv), ("Strict", strictv)):
        for other in ("PKI", "GS"):
            a, b = ("ELGS", vv["ELGS"]), (other, vv[other])
            if a in pooled and b in pooled:
                for key, kn in (("exposure", "Exp"), ("delay_med_s", "Delay"), ("honest_open", "Open")):
                    p_, n_ = pair(a, b, key); N[f"MP{lvl}{other}{kn}"] = fp(p_); N[f"MPn{lvl}{other}"] = str(n_)
    R = pd.DataFrame(rows).sort_values(["sch", "open"])
    R.to_csv(os.path.join(DATA, "operating_points.csv"), index=False)
    # ranges over unrounded values (T9: computed, never assembled from rounded cells)
    for lvl in ("Cal", "Strict"):
        q_ = R[R.lvl == lvl]
        N[f"Match{lvl}OpenMin"] = f"{q_.open.min():.1f}"; N[f"Match{lvl}OpenMax"] = f"{q_.open.max():.1f}"
        for _, r in q_.iterrows():
            for fld, fm in (("open", "{:.2f}"), ("exp", "{:.2f}"), ("delay", "{:.2f}"), ("rev", "{:.1f}"),
                            ("elo", "{:.2f}"), ("ehi", "{:.2f}"), ("n", "{:d}")):
                N[f"Op{r.sch}{lvl}{fld.capitalize()}"] = fm.format(int(r[fld]) if fld == "n" else r[fld])
    N["OpRevMin"] = f"{R.rev.min():.1f}"; N["OpRevMax"] = f"{R.rev.max():.1f}"
    rat = [R[(R.lvl == l_) & (R.sch == "ELGS")].exp.iloc[0] / R[(R.lvl == l_) & (R.sch == "GS")].exp.iloc[0] for l_ in ("Cal", "Strict")]
    N["OpGsRatioMax"] = f"{max(rat) * 100:.0f}"
    R = R[~R.dup]
    # ranges over each scheme's whole curve (every distinct setting)
    for sch in ("PKI", "GS", "ELGS"):
        r_ = R[R.sch == sch]
        N[f"OpCurve{sch}ExpMin"] = f"{r_.exp.min():.2f}"; N[f"OpCurve{sch}ExpMax"] = f"{r_.exp.max():.2f}"
        N[f"OpCurve{sch}DelayMin"] = f"{r_.delay.min():.2f}"; N[f"OpCurve{sch}DelayMax"] = f"{r_.delay.max():.2f}"
        N[f"OpCurve{sch}OpenMin"] = f"{r_.open.min():.2f}"; N[f"OpCurve{sch}OpenMax"] = f"{r_.open.max():.2f}"
        N[f"OpCurve{sch}N"] = str(len(r_))
    has_urban = os.path.exists(os.path.join(DATA, "sim_urban_runs.pkl"))
    fig, axs = plt.subplots(1, 3 if has_urban else 2, figsize=(7.16, 2.35))
    for ax, key, ylab, ttl in ((axs[0], "exp", "Falsified beacons accepted (%)", "(a) Exposure of receivers"),
                               (axs[1], "delay", "Median time to revocation (s)", "(b) Revocation delay")):
        for sch in ("PKI", "GS", "ELGS"):
            r = R[R.sch == sch].sort_values("open")
            lo_k, hi_k = ("elo", "ehi") if key == "exp" else ("dlo", "dhi")
            ax.errorbar(r.open, r[key], xerr=[r.open - r.lo, r.hi - r.open], yerr=[r[key] - r[lo_k], r[hi_k] - r[key]],
                        marker=MRK[sch], color=COL[sch], label=sch, capsize=2, lw=1.4, elinewidth=0.7)
        ax.set_xscale("log"); ax.set_xlabel("Honest vehicles opened (%)"); ax.set_ylabel(ylab)
        ax.set_title(ttl, fontsize=8)
    axs[0].legend(frameon=False, loc="upper right")
    if has_urban:
        urban(axs[2])
    fig.tight_layout(pad=0.3, w_pad=0.8); save(fig, "fig_s1")
    # epoch sweep (ELGS, afrac 0.2)
    sweep = []
    for L in (5, 10, 30, 60, 120):
        g = df[(df.scheme == ("ELGS" if L == 30 else f"ELGS-L{L}")) & (df.afrac == 0.2)]
        sweep.append((L, wilson(g.honest_opened.sum(), g.honest.sum()), ci(g.revoked.values * 100), ci(g.filter_fpr.values * 100),
                      ci(g.delay_med_s.values)))
        num(f"SweepNoCert{L}", g.nocert_share.mean() * 100, "{:.1f}"); num(f"SweepCov{L}", g.coverage.mean() * 100, "{:.1f}")
        num(f"SweepExp{L}", g.exposure.mean() * 100, "{:.2f}"); num(f"SweepBlk{L}", g.blocked_Benign.mean() * 100, "{:.2f}")
        num(f"SweepDelay{L}", g.delay_med_s.median(), "{:.2f}")
        num(f"SweepOpenN{L}", g.honest_opened.sum(), "{:d}"); num(f"SweepHonN{L}", g.honest.sum(), "{:,}")
    a_ = df[(df.scheme == "ELGS") & (df.afrac == 0.2)].set_index("seed").exposure
    b_ = df[(df.scheme == "ELGS-L120") & (df.afrac == 0.2)].set_index("seed").exposure
    j_ = a_.index.intersection(b_.index)
    num("SweepExpHigherN", int((b_[j_] > a_[j_]).sum()), "{:d}"); num("SweepExpPairN", len(j_), "{:d}")
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.1))
    Lx = [s[0] for s in sweep]
    for ax, idx, ylab, ttl in ((axs[0], 3, "Benign beacons withheld (%)", "(a) Detector false positives"),
                               (axs[1], 1, "Honest vehicles opened (%)", "(b) Privacy cost")):
        mu = [s[idx][0] for s in sweep]
        # openings: Wilson interval of the pooled count (never below zero); withheld: t interval
        h = [[m_ - s[idx][1] for m_, s in zip(mu, sweep)], [s[idx][2] - m_ for m_, s in zip(mu, sweep)]] if idx == 1 else [s[idx][1] for s in sweep]
        ax.errorbar(Lx, mu, yerr=h, marker="o", color=COL["ELGS"], capsize=2.5)
        ax.set_xscale("log"); ax.set_xticks(Lx); ax.set_xticklabels([str(x) for x in Lx])
        ax.set_xlabel("Epoch length $L$ (s)"); ax.set_ylabel(ylab); ax.set_title(ttl, fontsize=8)
    for i, s in enumerate(sweep):
        num(f"SweepFpr{s[0]}", s[3][0], "{:.2f}"); num(f"SweepOpen{s[0]}", s[1][0], "{:.2f}"); num(f"SweepRev{s[0]}", s[2][0], "{:.1f}")
    ax = axs[2]
    if G is not None:
        Gd, Ls, meas, pred = G
        ax.plot(Ls, np.array(meas) * 100, marker="o", color=COL["ELGS"], label="Epoch tags, measured")
        ax.plot(Ls, np.array(pred) * 100, ls="--", color=INK2, label=f"Eq. ({eqno('eq:plink')})")
        ax.axhline(Gd.pseudonym60.mean() * 100, color=COL["PKI"], ls=":", label="Pseudonyms, $\\Pi=60$ s")
        ax.set_xscale("log"); ax.set_xticks(Ls); ax.set_xticklabels([str(x) for x in Ls])
        ax.set_xlabel("Epoch length $L$ (s)"); ax.set_ylabel("Gaps still linkable (%)")
        ax.legend(frameon=False, fontsize=6.3, loc="lower right"); ax.set_title("(c) Linkability across gaps", fontsize=8)
    fig.tight_layout(pad=0.3, w_pad=1.0); save(fig, "fig_sweep")
    return df


# ---------------------------------------------------------------- S2
def urban(ax):
    """Urban-propagation variant: building shadowing, detectors retrained and recalibrated."""
    import glob as _g
    st = json.load(open(os.path.join(DATA, "buildings_stats.json")))
    num("BldN", st["blocks"], "{:d}"); num("BldShare", st["built_share"] * 100, "{:.1f}")
    num("BldSetback", st["setback_m"], "{:.0f}")
    rx = {}
    for tag, sub in (("Los", "train"), ("Urb", "utrain")):
        fs = _g.glob(os.path.join(ROOT, "code", "sim", "results", sub, f"{sub}_ELGS_s10*.rsu*.features.csv"))
        d = pd.concat([pd.read_csv(f, usecols=["d_obs", "label"]) for f in fs]); d = d[d.label == 0]
        rx[tag] = len(d)
        num(f"Rx{tag}Med", np.percentile(d.d_obs, 50), "{:.0f}"); num(f"Rx{tag}Pninetyfive", np.percentile(d.d_obs, 95), "{:.0f}")
    num("RxDrop", (1 - rx["Urb"] / rx["Los"]) * 100, "{:.0f}")
    det = json.load(open(os.path.join(DATA, "sim_detector_urban.json")))
    for sch in ("PKI", "GS", "ELGS"):
        num(f"UrbHo{sch}Tpr", det[sch]["heldout_tpr"], "{:.2f}"); num(f"UrbHo{sch}Fpr", det[sch]["heldout_fpr"] * 100, "{:.2f}")
    U = pd.read_pickle(os.path.join(DATA, "sim_urban_runs.pkl"))
    rng = np.random.default_rng(5)
    rows = []
    for scheme in U.scheme.unique():
        g = U[U.scheme == scheme]
        if scheme == "ELGS-noMBD":
            num("UrbExpNoMBD", g.exposure.mean() * 100, "{:.1f}"); continue
        sch = scheme.split("-")[0]; tag = "Strict" if scheme.endswith("strict") else "Cal"
        p_, lo_, hi_ = wilson(g.honest_opened.sum(), g.honest.sum())
        v = g.exposure.values; bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]
        r = dict(sch=sch, tag=tag, open=p_, lo=lo_, hi=hi_, exp=v.mean() * 100, elo=np.percentile(bs, 2.5) * 100,
                 ehi=np.percentile(bs, 97.5) * 100, delay=g.delay_med_s.median(), rev=g.revoked.mean() * 100,
                 cov=g.coverage.mean() * 100, n=len(g))
        rows.append(r)
        for k, fm in (("open", "{:.2f}"), ("exp", "{:.2f}"), ("elo", "{:.2f}"), ("ehi", "{:.2f}"), ("delay", "{:.2f}"),
                      ("rev", "{:.1f}"), ("cov", "{:.1f}")):
            N[f"Urb{sch}{tag}{k.capitalize()}"] = fm.format(r[k])
        N["UrbSeeds"] = str(g.seed.nunique())
        N[f"Urb{sch}{tag}NoCert"] = f"{g.nocert_share.mean() * 100:.1f}"
        N[f"Urb{sch}{tag}OpenN"] = str(int(g.honest_opened.sum())); N[f"Urb{sch}{tag}HonN"] = f"{int(g.honest.sum()):,}"
    R = pd.DataFrame(rows)
    cal = R[R.tag == "Cal"].set_index("sch")
    num("UrbGsExpRatio", cal.exp["ELGS"] / cal.exp["GS"] * 100, "{:.0f}")
    num("UrbGsDelayRatio", cal.delay["GS"] / cal.delay["ELGS"], "{:.1f}")
    fp = lambda v: "<0.001" if v < 0.001 else f"={v:.3f}"
    def pair(a, b, key):
        A = U[U.scheme == a].set_index("seed")[key]; B = U[U.scheme == b].set_index("seed")[key]
        j = A.index.intersection(B.index)
        return float(stats.wilcoxon(A[j].values, B[j].values).pvalue)
    for tg, suf in (("Cal", ""), ("Strict", "-strict")):
        for other in ("PKI", "GS"):
            for key, kn in (("exposure", "Exp"), ("delay_med_s", "Delay"), ("honest_open", "Open")):
                N[f"UrbP{tg}{other}{kn}"] = fp(pair("ELGS" + suf, other + suf, key))
    for sch in ("PKI", "GS", "ELGS"):
        r = R[R.sch == sch].sort_values("open")
        ax.errorbar(r.open, r.exp, xerr=[r.open - r.lo, r.hi - r.open], yerr=[r.exp - r.elo, r.ehi - r.exp],
                    marker=MRK[sch], color=COL[sch], label=sch, capsize=2, lw=1.4, elinewidth=0.7)
    ax.set_xscale("log"); ax.set_xlabel("Honest vehicles opened (%)")
    ax.set_ylabel("Falsified beacons accepted (%)"); ax.set_title("(c) Exposure with buildings", fontsize=8)


def s2():
    p = os.path.join(DATA, "sim_s2_runs.pkl")
    if not os.path.exists(p):
        return
    df = pd.read_pickle(p)
    dens = ["low", "med", "high"]
    num("NumSTwoVehLow", df[df.density == "low"].vehicles.mean(), "{:.0f}")
    num("NumSTwoVehMed", df[df.density == "med"].vehicles.mean(), "{:.0f}")
    num("NumSTwoVehHigh", df[df.density == "high"].vehicles.mean(), "{:.0f}")
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.2))
    for ax, key, sc, ylab, ttl, k in ((axs[0], "util", 100, "RSU processor busy (%)", "(a) RSU load, one core", 1),
                                      (axs[1], "busy", 100, "Channel busy ratio (%)", "(b) Channel load", 4)):
        for sch in ("PKI", "GS", "ELGS"):
            mu, h = zip(*[ci(df[(df.scheme == sch) & (df.density == d) & (df.cores == k)][key].values * sc) for d in dens])
            ax.errorbar(range(3), mu, yerr=h, marker=MRK[sch], color=COL[sch], label=sch, capsize=2.5)
        ax.set_xticks(range(3)); ax.set_xticklabels(["Low", "Medium", "High"])
        ax.set_xlabel("Traffic density"); ax.set_ylabel(ylab); ax.set_title(ttl, fontsize=8); ax.set_ylim(bottom=0)
    for sch in ("PKI", "GS", "ELGS"):
        for d, k in ((d_, k_) for d_ in dens for k_ in (1, 4)):
            num(f"STwoQ{sch}{d}{k}", ci(df[(df.scheme == sch) & (df.density == d) & (df.cores == k)].queue_ms.values)[0], "{:.2f}")
    axs[0].legend(frameon=False, loc="upper left")
    ax = axs[2]
    for sch in ("PKI", "GS", "ELGS"):
        mu, h = zip(*[ci(df[(df.scheme == sch) & (df.density == d) & (df.cores == 4)].coverage.values * 100) for d in dens])
        ax.errorbar(range(3), mu, yerr=h, marker=MRK[sch], color=COL[sch], label=sch, capsize=2.5)
        for d, v in zip(dens, mu):
            num(f"STwoCov{sch}{d}", v, "{:.1f}")
    ax.set_xticks(range(3)); ax.set_xticklabels(["Low", "Medium", "High"]); ax.set_xlabel("Traffic density")
    ax.set_ylabel("Benign beacons endorsed (%)"); ax.set_title("(c) Endorsement coverage, $n_c=4$", fontsize=8)
    fig.tight_layout(pad=0.3, w_pad=1.0); save(fig, "fig_s2")
    for sch in ("PKI", "GS", "ELGS"):
        for d_ in dens:
            for k in (1, 4):
                g = df[(df.scheme == sch) & (df.density == d_) & (df.cores == k)]
                num(f"STwoUtil{sch}{d_}{k}", g.util.mean() * 100, "{:.1f}")
                num(f"STwoQmax{sch}{d_}{k}", g.queue_max_ms.max(), "{:.1f}")
                num(f"STwoStale{sch}{d_}{k}", g.stale_share.mean() * 100, "{:.2f}")
            g = df[(df.scheme == sch) & (df.density == d_)]
            num(f"STwoBusy{sch}{d_}", g.busy.mean() * 100, "{:.1f}")
            num(f"STwoLat{sch}{d_}", g.endorse_lat_ms.mean(), "{:.1f}")


def abl():
    p = os.path.join(DATA, "sim_abl_runs.pkl")
    if not os.path.exists(p):
        return
    A = pd.read_pickle(p)
    S = pd.read_pickle(os.path.join(DATA, "sim_s1_runs.pkl"))
    base = S[(S.scheme == "ELGS") & (S.afrac == 0.2)]
    one = A[A.scheme == "ELGS-1tier"]
    for nm, g in (("Two", base), ("One", one)):
        mu, h = ci(g.honest_open.values * 100); num(f"Abl{nm}Open", mu, "{:.2f}"); num(f"Abl{nm}OpenCI", h, "{:.2f}")
        num(f"Abl{nm}OpenN", g.honest_opened.sum(), "{:d}")
        num(f"Abl{nm}Rev", g.revoked.mean() * 100, "{:.1f}"); num(f"Abl{nm}Delay", g.delay_med_s.median(), "{:.2f}")
        num(f"Abl{nm}Blk", g.blocked_Benign.mean() * 100, "{:.2f}")
    det = json.load(open(os.path.join(DATA, "sim_detector.json")))
    num("AblOneAlpha", f"10^{{{int(np.log10(det['ELGS1']['alpha']))}}}")
    cal = det["ELGS1"]["calibration"]; best = min(cal.values(), key=lambda r: r["benign_opened"])
    num("AblOneValOpen", best["benign_opened"], "{:d}"); num("AblOneValTotal", best["benign_total"], "{:d}")
    calE = det["ELGS"]["calibration"][str(det["ELGS"]["alpha"])]
    num("AblTwoValOpen", calE["benign_opened"], "{:d}"); num("AblTwoValTotal", calE["benign_total"], "{:d}")


def main():
    crypto(); veremi(); G = privacy(); s1(G); s2(); abl()
    with open(os.path.join(GEN, "numbers.tex"), "w") as f:
        f.write("% generated by code/figs/make_results.py -- do not edit\n")
        for k, v in sorted(N.items()):
            f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
    print(len(N), "numbers")


if __name__ == "__main__":
    main()
