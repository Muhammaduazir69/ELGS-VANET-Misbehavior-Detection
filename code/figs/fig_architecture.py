#!/usr/bin/env python3
"""Fig. 1: system architecture in the simulated downtown scenario.

Three bands, bottom to top: the road (vehicles, the attacker and its ghosts, a
roadside unit), the per-beacon pipeline inside the RSU, and the two authorities.
Coordinates are data units on a 100 x 64 canvas with equal aspect, so icon
scale s is in the same units as the boxes. Arrows run only through the gaps
between bands, and layout_check.py verifies that no label is crossed or clipped.
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icons as I
import layout_check

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "manuscript", "figures")
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "pdf.fonttype": 42,
                     "mathtext.fontset": "dejavuserif"})
BG = "#f4f7fa"; BODY = "#2f3d49"
W_, H_ = 100.0, 64.0
ax = None; OWNED = []


def T(x, y, s, own=None, **k):
    t = ax.text(x, y, s, **k)
    if own is not None:
        OWNED.append((t, own))
    return t


def box(x, y, w, h, fc, ec, lw=1.1, r=1.0, z=2, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z, ls=ls))
    return (x, y, x + w, y + h)


def arrow(p, q, color=I.INK, lw=1.4, ls="-", rad=0.0, z=9, ms=11):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, connectionstyle=f"arc3,rad={rad}", zorder=z,
                                 shrinkA=0, shrinkB=0))


def band(y0, y1, title, color):
    box(0.8, y0, 98.4, y1 - y0, "#ffffff", "#c3ced8", lw=1.0, r=1.2, z=1)
    ax.add_patch(FancyBboxPatch((0.8, y0), 3.2, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                fc=color, ec="none", zorder=2))
    T(2.4, (y0 + y1) / 2, title, rotation=90, ha="center", va="center", color="white",
      fontsize=7.4, fontweight="bold", zorder=3)


def card(x, y, w, h, color, title, lines, fs=6.8):
    own = box(x, y, w, h, I._tint(color, 0.88), color, lw=1.2, z=4)
    T(x + 1.2, y + h - 1.1, title, own=own, fontsize=7.6, fontweight="bold", color=I.INK, va="top", zorder=6)
    T(x + 1.2, y + h - 4.4, "\n".join(lines), own=own, fontsize=fs, color=BODY, va="top", zorder=6,
      linespacing=1.35)
    return own


def stage(x, y, w, h, n, title, lines, color):
    own = box(x, y, w, h, I._tint(color, 0.87), color, lw=1.3, z=4)
    ax.add_patch(Circle((x + 2.0, y + h - 2.0), 1.25, color=color, zorder=6))
    T(x + 2.0, y + h - 2.0, str(n), ha="center", va="center", color="white", fontsize=7.4,
      fontweight="bold", zorder=7)
    T(x + 3.9, y + h - 2.0, title, own=own, ha="left", va="center", fontsize=7.8, fontweight="bold",
      color=I.INK, zorder=7)
    T(x + 1.1, y + h - 4.6, "\n".join(lines), own=own, ha="left", va="top", fontsize=6.9, color=BODY,
      zorder=7, linespacing=1.38)


def ghost(x, y, s):
    """Phantom vehicle: dashed sedan outline with no body."""
    pts = [[x - 0.95 * s, y - 0.26 * s], [x + 0.95 * s, y - 0.26 * s], [x + 0.95 * s, y + 0.24 * s],
           [x + 0.45 * s, y + 0.24 * s], [x + 0.30 * s, y + 0.60 * s], [x - 0.30 * s, y + 0.60 * s],
           [x - 0.45 * s, y + 0.24 * s], [x - 0.95 * s, y + 0.24 * s]]
    ax.add_patch(Polygon(pts, closed=True, fc=I._tint(I.RED, 0.93), ec=I.RED, lw=1.0, ls=(0, (2.2, 1.6)),
                         alpha=0.9, zorder=4))
    for dx in (-0.5, 0.5):
        ax.add_patch(Circle((x + dx * s, y - 0.26 * s), 0.2 * s, fc="none", ec=I.RED, lw=0.9,
                            ls=(0, (1.5, 1.2)), zorder=5))


def skyline():
    """Low-contrast downtown blocks behind the road."""
    blocks = [(15.5, 5.2), (30, 5.8), (44.5, 4.6), (59, 5.6), (73.5, 4.8), (90, 4.4)]
    for bx, bh in blocks:
        ax.add_patch(Rectangle((bx, 7.6), 7.0, bh, fc="#e3e9ee", ec="#d3dbe2", lw=0.6, zorder=1.5))
        for wy in range(1, int(bh / 1.6) + 1):
            for wx in (1.2, 3.4, 5.6):
                ax.add_patch(Rectangle((bx + wx, 7.6 + wy * 1.6), 0.9, 0.7, fc="#f5f8fa", ec="none", zorder=1.6))


def main():
    global ax
    fig = plt.figure(figsize=(7.16, 7.16 * H_ / W_))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W_); ax.set_ylim(0, H_); ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W_, H_, color=BG, zorder=0))

    # ---------------- band 1: road scene ----------------
    band(0.8, 24.2, "Road (802.11p)", I.SLATE)
    skyline()
    ax.add_patch(Rectangle((4.0, 1.3), 95.2, 5.7, fc="#bfc8d0", ec="none", zorder=2))      # carriageway
    ax.add_patch(Rectangle((4.0, 7.0), 95.2, 0.6, fc="#dde3e8", ec="none", zorder=2))      # curb
    for k in range(23):
        ax.add_patch(Rectangle((5.0 + k * 4.2, 4.0), 2.2, 0.32, fc="white", ec="none", zorder=2.5))
    S = 4.3; YV = 3.6
    # roadside unit on the curb
    I.rsu(ax, 9.0, 8.9, s=4.0, arc_color=I.GREEN)
    T(12.4, 10.6, "RSU", fontsize=7.6, fontweight="bold", color=I.INK, zorder=8)
    vehicles = [(24.0, I.sedan, I.BLUE, "A"), (38.5, I.truck, "#2bae66", "B"), (53.5, I.bus, I.TEAL, "C")]
    for x, fn, col, nm in vehicles:
        fn(ax, x, YV + (0.15 if fn is I.sedan else 0.0), s=S, color=col)
        I.signal_arcs(ax, x, YV + 4.2, 1.7, color=col)
        bx = box(x - 5.6, 14.3, 11.2, 3.6, "#ffffff", col, lw=1.0, r=0.8, z=5)
        T(x, 16.1, f"$M$, $s$, $C_{{{nm},e}}$", own=bx, ha="center", va="center", fontsize=7.0, zorder=6)
    I.sedan(ax, 68.0, YV + 0.15, s=S, color=I.RED)
    ax.add_patch(Polygon([[71.6, 8.3], [69.9, 5.4], [73.3, 5.4]], closed=True, fc="#ffd23f", ec=I.INK, lw=0.9, zorder=9))
    T(71.6, 6.35, "!", ha="center", va="center", fontsize=7.5, fontweight="bold", color=I.INK, zorder=10)
    I.signal_arcs(ax, 66.4, YV + 4.2, 1.7, color=I.RED)
    bx = box(60.2, 14.3, 15.6, 3.6, "#ffffff", I.RED, lw=1.0, r=0.8, z=5)
    T(68.0, 16.1, "falsified $M'$, $C_{X,e}$", own=bx, ha="center", va="center", fontsize=7.0, color=I.RED, zorder=6)
    for gx in (77.4, 86.6):
        ghost(gx, YV + 0.15, S * 0.95)
    T(82.0, 11.0, "ghosts: same tag", ha="center", va="center", fontsize=6.6, color=I.RED, zorder=8,
      bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))
    own = card(83.0, 13.0, 15.4, 10.2, I.GREEN, "Endorsement",
               ["root $\\mathcal{R}_j$, Sig$_{\\mathrm{RSU}}(\\mathcal{R}_j)$,", "ids, Merkle paths,",
                "one frame / 100 ms"], fs=6.3)
    # beacons from the vehicles to the RSU antenna
    arrow((18.3, 16.1), (13.4, 15.3), color=I.BLUE, lw=1.2, ls=(0, (3, 2)), ms=9)
    T(13.0, 20.2, "signed beacons", fontsize=6.6, color=I.BLUE, ha="left", va="center", zorder=8)

    # ---------------- band 2: RSU pipeline ----------------
    band(26.0, 46.6, "Inside the RSU", I.BLUE)
    sw, sg, sy, sh = 16.6, 2.6, 28.4, 15.6
    xs = [5.0 + k * (sw + sg) for k in range(5)]
    stage(xs[0], sy, sw, sh, 1, "Admit", ["fresh: $|t-t_s|\\leq W_f$", "certificate known?", "cuckoo filter on tag", "revoked tag: drop"], I.RED)
    stage(xs[1], sy, sw, sh, 2, "Verify", ["new $C_{i,e}$: ELGS,", "once per epoch;", "beacon: ECDSA,", "51 $\\mu$s, $n_c$ cores"], I.BLUE)
    stage(xs[2], sy, sw, sh, 3, "Detect", ["15 identity-free", "features over the", "history of tag $T_{i,e}$;", "random forest $\\hat y$"], I.TEAL)
    stage(xs[3], sy, sw, sh, 4, "Two-tier gate", ["$\\hat y>0.5$: withhold", "$\\hat y>\\tau_{\\mathrm{e}}^{(\\kappa)}$: evidence", "SPRT per tag;", "$\\Lambda\\geq\\Lambda_{\\mathrm{hi}}$: report"], I.ORANGE)
    stage(xs[4], sy, sw, sh, 5, "Endorse", ["accepted ids as", "Merkle leaves; one", "ECDSA signature", "per batch root"], I.GREEN)
    for a, b in zip(xs[:-1], xs[1:]):
        arrow((a + sw + 0.3, sy + sh / 2), (b - 0.3, sy + sh / 2), ms=10, lw=1.3)
    # RSU antenna -> stage 1, stage 5 -> endorsement card
    arrow((9.0, 18.0), (9.0, sy - 0.2), color=I.BLUE, lw=1.4)
    arrow((xs[4] + sw / 2, sy - 0.2), (xs[4] + sw / 2, 23.4), color=I.GREEN, lw=1.4)

    # ---------------- band 3: authorities ----------------
    band(48.4, 63.2, "Authorities", I.PURPLE)
    ow = card(5.0, 50.0, 35.2, 11.6, I.RED, "LTA: forward revocation",
              ["pushes the revoked member's tags of the", "current and next epoch to every RSU;",
               "earlier epochs stay unlinkable"])
    I.server(ax, 47.0, 56.6, s=5.2, color=I.DARK)
    T(47.0, 50.1, "TA (issuer)", ha="center", fontsize=7.0, fontweight="bold", color=I.INK, zorder=8)
    I.server(ax, 57.2, 56.6, s=5.2, color=I.PURPLE)
    T(57.2, 50.1, "LTA (opener)", ha="center", fontsize=7.0, fontweight="bold", color=I.INK, zorder=8)
    arrow((50.0, 59.2), (54.0, 59.2), color=I.SLATE, lw=1.2, ms=9)
    T(52.0, 60.9, "$gpk$", ha="center", fontsize=6.6, color=I.SLATE, zorder=8)
    card(63.4, 50.0, 35.0, 11.6, I.PURPLE, "LTA: evidence-gated opening",
         ["Open$(\\sigma)\\rightarrow A_i$ only on an RSU report;",
          "the suspect's own signed beacons are", "the evidence, so it can be audited"])
    # stage 4 -> opening card, revocation card -> stage 1
    xr = xs[3] + sw / 2
    arrow((xr, sy + sh + 0.2), (xr, 50.0 - 0.2), color=I.ORANGE, lw=1.5)
    T(xr + 1.0, 47.5, "report", fontsize=6.6, color=I.ORANGE, ha="left", va="center", zorder=10,
      bbox=dict(fc="white", ec="none", pad=0.4))
    xv = xs[0] + sw / 2
    arrow((xv, 50.0 - 0.2), (xv, sy + sh + 0.2), color=I.RED, lw=1.5, ls=(0, (4, 2)))
    T(xv + 1.0, 47.5, "revoked tags", fontsize=6.6, color=I.RED, ha="left", va="center", zorder=10,
      bbox=dict(fc="white", ec="none", pad=0.4))

    probs = layout_check.check(fig, ax, OWNED)
    for p in probs:
        print("LAYOUT:", p)
    fig.savefig(os.path.join(OUT, "fig_architecture.pdf"), facecolor=BG)
    fig.savefig(os.path.join(OUT, "fig_architecture.png"), dpi=220, facecolor=BG)
    return probs


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
