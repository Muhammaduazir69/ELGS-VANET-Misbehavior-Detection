#!/usr/bin/env python3
"""Fig. 2: epoch timeline -- synchronized tag rotation, bounded linkability,
evidence-gated opening and forward revocation, with the vehicles drawn as icons."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icons as I
import layout_check

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "manuscript", "figures")
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "pdf.fonttype": 42,
                     "mathtext.fontset": "dejavuserif"})
FW, FH = 3.5, 2.85
XW = 10.0; YH = XW * FH / FW


def main():
    fig = plt.figure(figsize=(FW, FH))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, XW); ax.set_ylim(0, YH); ax.set_aspect("equal")
    ax.axis("off")
    owned = []
    x0 = 1.75; ew = (XW - 0.1 - x0) / 3
    ep = [(x0 + k * ew, x0 + (k + 1) * ew, lab) for k, lab in enumerate(("$e$", "$e+1$", "$e+2$"))]
    top = YH - 0.55; bot = 2.05
    for i, (a, b, lab) in enumerate(ep):
        ax.add_patch(Rectangle((a, bot), b - a, top - bot, fc="#eef2f6" if i % 2 == 0 else "#ffffff",
                               ec="none", zorder=0))
        ax.text((a + b) / 2, top + 0.25, f"epoch {lab}", ha="center", va="center", fontsize=7.6, color=I.INK)
        ax.plot([a, a], [bot, top], color="#9aa7b0", lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.plot([ep[-1][1]] * 2, [bot, top], color="#9aa7b0", lw=0.8, ls=(0, (3, 2)), zorder=1)
    # linkable-window bracket
    ax.add_patch(FancyArrowPatch((ep[0][0] + 0.05, top - 0.3), (ep[0][1] - 0.05, top - 0.3), arrowstyle="<->",
                                 mutation_scale=7, color=I.SLATE, lw=0.9, shrinkA=0, shrinkB=0, zorder=3))
    t = ax.text((ep[0][0] + ep[0][1]) / 2, top - 0.62, "linkable for $L$ s", ha="center", va="center",
                fontsize=6.3, color=I.SLATE)
    rows = [(top - 1.45, "A", I.BLUE, I.sedan), (top - 2.55, "B", I.GREEN, I.truck), (top - 3.65, "X", I.RED, I.sedan)]
    for y, nm, col, fn in rows:
        fn(ax, 0.72, y - 0.12, s=0.5, color=col)
        ax.text(1.42, y + 0.05, nm, ha="center", va="center", fontsize=8.4, fontweight="bold", color=col)
        for k, (a, b, lab) in enumerate(ep):
            sub = ["e", "e+1", "e+2"][k]
            revoked = nm == "X" and k >= 1
            own = (a + 0.16, y - 0.36, b - 0.16, y + 0.36)
            ax.add_patch(FancyBboxPatch((own[0], own[1]), own[2] - own[0], own[3] - own[1],
                                        boxstyle="round,pad=0,rounding_size=0.16",
                                        fc="#ffffff" if revoked else I._tint(col, 0.82), ec=col, lw=1.0,
                                        ls=(0, (2, 2)) if revoked else "-", zorder=3))
            txt = f"$T_{{X,{sub}}}$ in filter" if revoked else f"$T_{{{nm},{sub}}}$"
            owned.append((ax.text((a + b) / 2, y, txt, ha="center", va="center", fontsize=7.2 if not revoked else 6.6,
                                  color=I.RED if revoked else I.INK, zorder=4), own))
    # attacker warning badge
    yx = rows[2][0]
    ax.add_patch(Polygon([[1.02, yx + 0.42], [0.86, yx + 0.14], [1.18, yx + 0.14]], closed=True, fc="#ffd23f",
                         ec=I.INK, lw=0.6, zorder=9))
    # event strip: the RSU under X's tag reports, the LTA opens and revokes forward
    ys = 1.3; xr = ep[0][1] - 0.45; xl = 6.75
    I.rsu(ax, xr, ys - 0.62, s=0.44, arc_color=I.ORANGE)
    ax.text(xr - 0.42, ys - 0.38, "RSU", ha="right", va="center", fontsize=6.3, fontweight="bold", color=I.INK)
    ax.add_patch(FancyArrowPatch((xr, yx - 0.38), (xr, ys + 0.42), arrowstyle="-|>",
                                 mutation_scale=8, color=I.ORANGE, lw=1.1, shrinkA=0, shrinkB=0, zorder=5))
    I.server(ax, xl, ys - 0.1, s=0.62, color=I.PURPLE)
    ax.text(xl, ys - 0.72, "LTA", ha="center", va="center", fontsize=6.3, fontweight="bold", color=I.INK)
    ax.add_patch(FancyArrowPatch((xr + 0.45, ys - 0.1), (xl - 0.42, ys - 0.1), arrowstyle="-|>", mutation_scale=8,
                                 color=I.ORANGE, lw=1.1, shrinkA=0, shrinkB=0, zorder=5))
    ax.text((xr + xl) / 2, ys + 0.18, "SPRT report", ha="center", va="center", fontsize=6.3, color=I.ORANGE)
    ax.add_patch(FancyArrowPatch((xl, ys + 0.45), (ep[1][0] + ew * 0.62, yx - 0.38), arrowstyle="-|>",
                                 mutation_scale=8, color=I.RED, lw=1.1, ls=(0, (3, 2)),
                                 connectionstyle="arc3,rad=0.2", shrinkA=0, shrinkB=0, zorder=5))
    ax.text(8.75, ys - 0.1, "opens, then\npushes next\ntags to RSUs", ha="center", va="center", fontsize=6.2,
            color=I.RED, linespacing=1.05)
    ax.text(XW / 2, 0.16, "all tags change at once: no lone pseudonym change to follow", ha="center",
            va="center", fontsize=6.0, color=I.SLATE, style="italic")
    probs = layout_check.check(fig, ax, owned)
    for p in probs:
        print("LAYOUT:", p)
    fig.savefig(os.path.join(OUT, "fig_timeline.pdf")); fig.savefig(os.path.join(OUT, "fig_timeline.png"), dpi=260)
    return probs


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
