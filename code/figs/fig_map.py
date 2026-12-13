#!/usr/bin/env python3
"""Fig. 3: JubST downtown crop with RSU positions and measured reception radius."""
import glob, json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
sys.path.append("/usr/local/share/sumo/tools")
import sumolib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icons as I

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(ROOT, "manuscript", "figures")
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "pdf.fonttype": 42, "font.size": 8})


def main():
    net = sumolib.net.readNet(os.path.join(ROOT, "code", "sim", "sumo", "jubail_dt.net.xml"))
    xmin, ymin, xmax, ymax = net.getBoundary(); m = 25
    rsu = np.loadtxt(os.path.join(ROOT, "code", "sim", "sumo", "rsu_positions12.txt"))
    # Veins coordinates -> SUMO: x_s = x_o - m + xmin ; y_s = ymax - (y_o - m)
    rx, ry = rsu[:, 0] - m + xmin, ymax - (rsu[:, 1] - m)
    feats = glob.glob(os.path.join(ROOT, "code", "sim", "results", "train", "train_ELGS_s10*.rsu*.features.csv"))
    rad = {}
    for f in feats:
        d = pd.read_csv(f, usecols=["rsu", "d_obs", "label"])
        d = d[d.label == 0]
        for r, g in d.groupby("rsu"):
            rad.setdefault(r, []).append(g.d_obs.values)
    radius = {r: float(np.percentile(np.concatenate(v), 95)) for r, v in rad.items()}
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    from matplotlib.patches import Polygon as _Poly
    from matplotlib.lines import Line2D
    for blk in json.load(open(os.path.join(ROOT, "code", "sim", "sumo", "buildings_sumo.json"))):
        ax.add_patch(_Poly(np.array(blk) / 1000, closed=True, fc="#e9dccb", ec="#c9b79f", lw=0.3, zorder=0.5))
    for e in net.getEdges():
        sh = np.array(e.getShape())
        w = 0.35 + 0.25 * min(e.getLaneNumber(), 3)
        ax.plot(sh[:, 0] / 1000, sh[:, 1] / 1000, color="#7b8794", lw=w, solid_capstyle="round", zorder=1)
    for i, (x, y) in enumerate(zip(rx, ry)):
        ax.plot(x / 1000, y / 1000, marker="^", ms=6.5, color=I.RED, mec=I.INK, mew=0.6, zorder=3)
        ax.text(x / 1000 + 0.045, y / 1000 + 0.045, f"{i}", fontsize=6.3, zorder=4, color=I.INK, fontweight="bold",
                bbox=dict(fc="white", ec="none", pad=0.3, alpha=0.8))
    # 500 m scale bar
    x0, y0 = xmin / 1000 + 0.05, ymin / 1000 + 0.02
    ax.plot([x0, x0 + 0.5], [y0, y0], color=I.INK, lw=1.6, solid_capstyle="butt", zorder=5)
    ax.text(x0 + 0.25, y0 + 0.05, "500 m", ha="center", fontsize=6.3, color=I.INK, zorder=5)
    hs = [Line2D([], [], marker="^", ls="", ms=6, color=I.RED, mec=I.INK, label="RSU (12)"),
          Line2D([], [], color="#7b8794", lw=1.0, label="road"),
          _Poly([[0, 0]], fc="#e9dccb", ec="#c9b79f", label="building block")]
    ax.legend(handles=hs, loc="upper left", fontsize=6.2, frameon=True, framealpha=0.9, borderpad=0.4,
              handlelength=1.4, ncol=3, bbox_to_anchor=(0.0, 1.13), columnspacing=0.9)
    ax.set_xlim(xmin / 1000 - 0.05, xmax / 1000 + 0.05); ax.set_ylim(ymin / 1000 - 0.05, ymax / 1000 + 0.05)
    ax.set_aspect("equal"); ax.set_xlabel("x (km, UTM 38N offset)"); ax.set_ylabel("y (km)")
    ax.tick_params(labelsize=7)
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "fig_map.pdf")); fig.savefig(os.path.join(OUT, "fig_map.png"), dpi=220)
    with open(os.path.join(ROOT, "data", "rsu_radius.txt"), "w") as f:
        for r in sorted(radius):
            f.write(f"{r} {radius[r]:.1f}\n")
    print(radius)


if __name__ == "__main__":
    main()
