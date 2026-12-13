#!/usr/bin/env python3
"""
icons.py  --  custom flat-design vector node icons for TRIDENT-VNDN diagrams.

Each icon is drawn at a center (x, y) with a uniform scale s on a matplotlib
Axes, in a clean "canvas-style" flat aesthetic: soft drop shadow, flat fills,
subtle outline, small highlights. Icons share a consistent visual language so
that scenario diagrams read as a coherent infographic.

Public icons:
  sedan, truck, bus, emergency, attacker      (vehicles, side view)
  rsu, gnb                                     (infrastructure)
  server                                       (content producer)
  signal_arcs, badge_warning                   (decorations)
"""
import numpy as np
from matplotlib.patches import (FancyBboxPatch, Circle, Polygon, Wedge,
                                Rectangle, Ellipse, PathPatch, FancyArrowPatch)
from matplotlib.path import Path

INK = "#22303c"
SHADOW = "#9aa7b0"

# palette
BLUE = "#3b7dd8"
GREEN = "#2bae66"
ORANGE = "#f0a032"
PURPLE = "#8e5bd0"
RED = "#d6453d"
TEAL = "#1ba0a2"
SLATE = "#5b6b7a"
DARK = "#37474f"


def _shadow(ax, x, y, w, h, s):
    ax.add_patch(Ellipse((x, y - 0.46 * s), w * s, h * s, fc=SHADOW,
                         ec="none", alpha=0.30, zorder=1))


def _wheel(ax, x, y, r, z=6):
    ax.add_patch(Circle((x, y), r, fc="#2b2f33", ec=INK, lw=1.0, zorder=z))
    ax.add_patch(Circle((x, y), r * 0.45, fc="#c9d2d9", ec=INK, lw=0.6, zorder=z + 1))


def sedan(ax, x, y, s=1.0, color=BLUE, label_top=None):
    """Side-view sedan."""
    _shadow(ax, x, y, 2.0, 0.34, s)
    # lower body
    ax.add_patch(FancyBboxPatch((x - 0.95 * s, y - 0.26 * s), 1.9 * s, 0.52 * s,
                 boxstyle="round,pad=0,rounding_size=0.16", fc=color, ec=INK,
                 lw=1.3, zorder=4))
    # cabin / roof (trapezoid)
    roof = Polygon([[x - 0.45 * s, y + 0.24 * s], [x + 0.45 * s, y + 0.24 * s],
                    [x + 0.30 * s, y + 0.60 * s], [x - 0.30 * s, y + 0.60 * s]],
                   closed=True, fc=color, ec=INK, lw=1.3, zorder=4)
    ax.add_patch(roof)
    # windows
    ax.add_patch(Polygon([[x - 0.38 * s, y + 0.27 * s], [x - 0.04 * s, y + 0.27 * s],
                          [x - 0.04 * s, y + 0.55 * s], [x - 0.26 * s, y + 0.55 * s]],
                 closed=True, fc="#dff0fb", ec=INK, lw=0.7, zorder=5))
    ax.add_patch(Polygon([[x + 0.04 * s, y + 0.27 * s], [x + 0.38 * s, y + 0.27 * s],
                          [x + 0.26 * s, y + 0.55 * s], [x + 0.04 * s, y + 0.55 * s]],
                 closed=True, fc="#dff0fb", ec=INK, lw=0.7, zorder=5))
    # headlight + taillight
    ax.add_patch(Circle((x + 0.88 * s, y + 0.02 * s), 0.07 * s, fc="#fff3c4", ec=INK, lw=0.6, zorder=5))
    ax.add_patch(Circle((x - 0.88 * s, y + 0.02 * s), 0.06 * s, fc="#f3a3a0", ec=INK, lw=0.6, zorder=5))
    _wheel(ax, x - 0.5 * s, y - 0.26 * s, 0.20 * s)
    _wheel(ax, x + 0.5 * s, y - 0.26 * s, 0.20 * s)
    if label_top:
        ax.text(x, y + 0.78 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


def truck(ax, x, y, s=1.0, color=ORANGE, label_top=None):
    """Side-view delivery truck (cab + box)."""
    _shadow(ax, x, y, 2.3, 0.36, s)
    # cargo box
    ax.add_patch(FancyBboxPatch((x - 1.05 * s, y - 0.26 * s), 1.25 * s, 0.86 * s,
                 boxstyle="round,pad=0,rounding_size=0.06", fc="#e7ebee", ec=INK,
                 lw=1.3, zorder=4))
    # cab
    ax.add_patch(FancyBboxPatch((x + 0.22 * s, y - 0.26 * s), 0.82 * s, 0.6 * s,
                 boxstyle="round,pad=0,rounding_size=0.12", fc=color, ec=INK,
                 lw=1.3, zorder=4))
    ax.add_patch(Polygon([[x + 0.42 * s, y + 0.06 * s], [x + 0.86 * s, y + 0.06 * s],
                          [x + 0.86 * s, y + 0.34 * s], [x + 0.5 * s, y + 0.34 * s]],
                 closed=True, fc="#dff0fb", ec=INK, lw=0.7, zorder=5))
    _wheel(ax, x - 0.55 * s, y - 0.26 * s, 0.21 * s)
    _wheel(ax, x + 0.62 * s, y - 0.26 * s, 0.21 * s)
    if label_top:
        ax.text(x, y + 0.98 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


def bus(ax, x, y, s=1.0, color=GREEN, label_top=None):
    """Side-view bus."""
    _shadow(ax, x, y, 2.5, 0.36, s)
    ax.add_patch(FancyBboxPatch((x - 1.2 * s, y - 0.26 * s), 2.4 * s, 0.82 * s,
                 boxstyle="round,pad=0,rounding_size=0.18", fc=color, ec=INK,
                 lw=1.3, zorder=4))
    for i in range(4):
        wx = x - 0.95 * s + i * 0.5 * s
        ax.add_patch(FancyBboxPatch((wx, y + 0.16 * s), 0.34 * s, 0.3 * s,
                     boxstyle="round,pad=0,rounding_size=0.05", fc="#dff0fb",
                     ec=INK, lw=0.6, zorder=5))
    _wheel(ax, x - 0.6 * s, y - 0.26 * s, 0.2 * s)
    _wheel(ax, x + 0.7 * s, y - 0.26 * s, 0.2 * s)
    if label_top:
        ax.text(x, y + 0.94 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


def emergency(ax, x, y, s=1.0, color="#e8eef2", label_top=None):
    """Ambulance/emergency vehicle with a light bar."""
    sedan(ax, x, y, s, color=color)
    # light bar
    ax.add_patch(Rectangle((x - 0.22 * s, y + 0.60 * s), 0.18 * s, 0.10 * s, fc=RED, ec=INK, lw=0.6, zorder=6))
    ax.add_patch(Rectangle((x + 0.04 * s, y + 0.60 * s), 0.18 * s, 0.10 * s, fc=BLUE, ec=INK, lw=0.6, zorder=6))
    # red cross
    ax.add_patch(Rectangle((x - 0.05 * s, y - 0.12 * s), 0.10 * s, 0.26 * s, fc=RED, ec="none", zorder=6))
    ax.add_patch(Rectangle((x - 0.13 * s, y - 0.04 * s), 0.26 * s, 0.10 * s, fc=RED, ec="none", zorder=6))
    if label_top:
        ax.text(x, y + 0.82 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


def badge_warning(ax, x, y, s=1.0):
    """Small warning-triangle badge."""
    tri = Polygon([[x, y + 0.22 * s], [x - 0.2 * s, y - 0.14 * s],
                   [x + 0.2 * s, y - 0.14 * s]], closed=True, fc="#ffd23f",
                  ec=INK, lw=1.0, zorder=9)
    ax.add_patch(tri)
    ax.text(x, y + 0.0 * s, "!", ha="center", va="center", fontsize=8 * s + 4,
            fontweight="bold", color=INK, zorder=10)


def attacker(ax, x, y, s=1.0, label_top=None):
    """Malicious vehicle: red sedan with a warning badge."""
    sedan(ax, x, y, s, color=RED)
    badge_warning(ax, x + 0.55 * s, y + 0.62 * s, 0.9 * s)
    if label_top:
        ax.text(x, y + 0.86 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=RED, fontweight="bold", zorder=8)


def signal_arcs(ax, x, y, s=1.0, color=GREEN, n=3, z=3):
    for i in range(n):
        r = (0.4 + i * 0.34) * s
        ax.add_patch(Wedge((x, y), r, 35, 145, width=0.07 * s, fc=color,
                           alpha=0.65 - i * 0.13, ec="none", zorder=z))


def rsu(ax, x, y, s=1.0, color=SLATE, label_top=None, arc_color=GREEN):
    """Roadside unit: pole + equipment cabinet + antenna mast + signal arcs."""
    _shadow(ax, x, y, 1.1, 0.3, s)
    # pole
    ax.add_patch(Rectangle((x - 0.07 * s, y - 0.3 * s), 0.14 * s, 1.5 * s,
                 fc="#7a8896", ec=INK, lw=1.0, zorder=4))
    # cabinet
    ax.add_patch(FancyBboxPatch((x - 0.34 * s, y + 0.05 * s), 0.68 * s, 0.6 * s,
                 boxstyle="round,pad=0,rounding_size=0.08", fc=color, ec=INK,
                 lw=1.3, zorder=5))
    ax.add_patch(Rectangle((x - 0.22 * s, y + 0.2 * s), 0.44 * s, 0.3 * s,
                 fc="#cfe8ff", ec=INK, lw=0.6, zorder=6))
    # mast + antenna
    ax.add_patch(Rectangle((x - 0.03 * s, y + 1.15 * s), 0.06 * s, 0.4 * s, fc=INK, ec="none", zorder=5))
    ax.add_patch(Circle((x, y + 1.6 * s), 0.07 * s, fc=RED, ec=INK, lw=0.6, zorder=6))
    signal_arcs(ax, x, y + 1.2 * s, s * 0.9, color=arc_color, z=3)
    if label_top:
        ax.text(x, y + 1.86 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, fontweight="bold", zorder=8)


def gnb(ax, x, y, s=1.0, label_top=None):
    """Cellular base station (taller tower)."""
    _shadow(ax, x, y, 1.2, 0.3, s)
    ax.add_patch(Polygon([[x - 0.22 * s, y - 0.3 * s], [x + 0.22 * s, y - 0.3 * s],
                          [x + 0.08 * s, y + 1.4 * s], [x - 0.08 * s, y + 1.4 * s]],
                 closed=True, fc="#6b7884", ec=INK, lw=1.2, zorder=4))
    for yy in (0.1, 0.55, 1.0):
        ax.add_patch(Rectangle((x - 0.18 * s + 0.36 * s * yy / 1.4, y + yy * s),
                     0.36 * s * (1 - yy / 1.8), 0.04 * s, fc=INK, ec="none", zorder=5))
    signal_arcs(ax, x, y + 1.3 * s, s, color=BLUE, z=3)
    if label_top:
        ax.text(x, y + 1.7 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


def server(ax, x, y, s=1.0, color="#455a64", label_top=None):
    """Content producer / server rack."""
    _shadow(ax, x, y, 1.0, 0.28, s)
    ax.add_patch(FancyBboxPatch((x - 0.4 * s, y - 0.5 * s), 0.8 * s, 1.0 * s,
                 boxstyle="round,pad=0,rounding_size=0.06", fc=color, ec=INK,
                 lw=1.3, zorder=4))
    for i in range(3):
        yy = y + 0.25 * s - i * 0.28 * s
        ax.add_patch(Rectangle((x - 0.3 * s, yy), 0.6 * s, 0.14 * s, fc="#90a4ae",
                     ec=INK, lw=0.5, zorder=5))
        ax.add_patch(Circle((x + 0.2 * s, yy + 0.07 * s), 0.03 * s, fc="#7CFC00", ec="none", zorder=6))
    if label_top:
        ax.text(x, y + 0.66 * s, label_top, ha="center", va="bottom",
                fontsize=8.5 * s + 5, color=INK, zorder=8)


# legend helper -------------------------------------------------------------
def legend_chip(ax, x, y, kind, text, s=0.5):
    fn = {"sedan": sedan, "truck": truck, "bus": bus, "emergency": emergency,
          "rsu": rsu, "attacker": attacker, "server": server}[kind]
    fn(ax, x, y, s)
    ax.text(x + 0.9, y, text, va="center", ha="left", fontsize=10.5, color=INK)


# ===========================================================================
#  TRIDENT diagram icons (figures 1-3): NDN primitives, control-loop stages,
#  and control-plane blocks. Colours are semantic and reused across figures:
#    PIT  -> red     (exhausted by flooding)
#    CS   -> orange  (polluted / poisoned)
#    FIB  -> purple  (hijacked)
#    fwd  -> teal    (gray-holed)
#  so a reader can follow one color from the attack to the primitive it hits.
# ===========================================================================

PIT_C = "#d6453d"      # red
CS_C = "#f0a032"       # orange
FIB_C = "#8e5bd0"      # purple
FWD_C = "#1ba0a2"      # teal


def _tint(hex_color, f=0.86):
    """Lighten a hex color toward white by factor f (0=white, 1=color)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def ndn_table(ax, x, y, s=1.0, kind="PIT", color=None, label=True, z=4):
    """An NDN data-structure card (PIT / CS / FIB): titled header + table rows."""
    color = color or {"PIT": PIT_C, "CS": CS_C, "FIB": FIB_C}.get(kind, SLATE)
    w, h = 1.5 * s, 1.25 * s
    _shadow(ax, x, y - 0.16 * s, 1.4, 0.26, s)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                 boxstyle="round,pad=0,rounding_size=0.08", fc="#ffffff",
                 ec=color, lw=1.6 * s, zorder=z))
    # header band
    ax.add_patch(FancyBboxPatch((x - w / 2, y + h / 2 - 0.34 * s), w, 0.34 * s,
                 boxstyle="round,pad=0,rounding_size=0.08", fc=color, ec=color,
                 lw=1.0, zorder=z + 1))
    ax.add_patch(Rectangle((x - w / 2, y + h / 2 - 0.42 * s), w, 0.12 * s,
                 fc=color, ec="none", zorder=z + 1))
    if label:
        ax.text(x, y + h / 2 - 0.17 * s, kind, ha="center", va="center",
                color="white", fontsize=8.6 * s + 2.6, fontweight="bold", zorder=z + 3)
    # rows
    for i in range(3):
        yy = y + 0.12 * s - i * 0.26 * s
        ax.add_patch(Rectangle((x - w / 2 + 0.14 * s, yy), w - 0.28 * s, 0.055 * s,
                     fc=_tint(color, 0.45), ec="none", zorder=z + 2))
        ax.add_patch(Rectangle((x - w / 2 + 0.14 * s, yy - 0.10 * s),
                     (w - 0.28 * s) * 0.62, 0.055 * s,
                     fc="#c9d2d9", ec="none", zorder=z + 2))
    return w, h


def shield(ax, x, y, s=1.0, color=BLUE, check=True, z=5):
    """Defend: a shield outline with an optional check."""
    w, h = 0.72 * s, 0.92 * s
    pts = [[x, y + h / 2], [x + w / 2, y + h / 4], [x + w / 2, y - h / 6],
           [x, y - h / 2], [x - w / 2, y - h / 6], [x - w / 2, y + h / 4]]
    ax.add_patch(Polygon(pts, closed=True, fc=_tint(color, 0.30), ec=color,
                         lw=1.7 * s, zorder=z, joinstyle="round"))
    if check:
        ax.plot([x - 0.17 * s, x - 0.03 * s, x + 0.20 * s],
                [y + 0.02 * s, y - 0.13 * s, y + 0.19 * s],
                color="white", lw=2.4 * s, solid_capstyle="round", zorder=z + 1)


def radar(ax, x, y, s=1.0, color=PURPLE, z=5):
    """Detect: radar dish sweep (concentric arcs + blip)."""
    ax.add_patch(Circle((x, y), 0.46 * s, fc=_tint(color, 0.30), ec=color,
                        lw=1.7 * s, zorder=z))
    for r in (0.16, 0.30):
        ax.add_patch(Wedge((x, y), r * s, 20, 160, width=0.035 * s, fc=color,
                           ec="none", alpha=0.75, zorder=z + 1))
    ax.plot([x, x + 0.30 * s], [y, y + 0.28 * s], color=color, lw=2.0 * s,
            solid_capstyle="round", zorder=z + 1)
    ax.add_patch(Circle((x + 0.22 * s, y - 0.18 * s), 0.065 * s, fc=RED,
                        ec="none", zorder=z + 2))


def wrench(ax, x, y, s=1.0, color=RED, z=5):
    """Remediate: wrench at 45 deg."""
    ax.add_patch(Circle((x, y), 0.46 * s, fc=_tint(color, 0.30), ec=color,
                        lw=1.7 * s, zorder=z))
    a = np.deg2rad(45.0)
    dx, dy = np.cos(a), np.sin(a)
    ax.plot([x - 0.22 * s * dx, x + 0.20 * s * dx],
            [y - 0.22 * s * dy, y + 0.20 * s * dy],
            color=color, lw=3.4 * s, solid_capstyle="round", zorder=z + 1)
    # open jaw
    ax.add_patch(Wedge((x + 0.24 * s * dx, y + 0.24 * s * dy), 0.15 * s,
                       np.rad2deg(a) + 42, np.rad2deg(a) - 42 + 360,
                       width=0.075 * s, fc=color, ec="none", zorder=z + 2))
    ax.add_patch(Circle((x - 0.25 * s * dx, y - 0.25 * s * dy), 0.075 * s,
                        fc=color, ec="none", zorder=z + 2))


def recycle(ax, x, y, s=1.0, color=GREEN, z=5):
    """Recover: circular restore arrow."""
    ax.add_patch(Circle((x, y), 0.46 * s, fc=_tint(color, 0.30), ec=color,
                        lw=1.7 * s, zorder=z))
    ax.add_patch(Wedge((x, y), 0.30 * s, -50, 210, width=0.075 * s, fc=color,
                       ec="none", zorder=z + 1))
    a = np.deg2rad(-50.0)
    hx, hy = x + 0.265 * s * np.cos(a), y + 0.265 * s * np.sin(a)
    ax.add_patch(Polygon([[hx + 0.13 * s, hy + 0.02 * s],
                          [hx - 0.06 * s, hy + 0.13 * s],
                          [hx - 0.05 * s, hy - 0.13 * s]],
                 closed=True, fc=color, ec="none", zorder=z + 2))


def gauge(ax, x, y, s=1.0, color=ORANGE, z=5):
    """Diagnose: semicircular gauge with a needle."""
    ax.add_patch(Circle((x, y), 0.46 * s, fc=_tint(color, 0.30), ec=color,
                        lw=1.7 * s, zorder=z))
    ax.add_patch(Wedge((x, y - 0.10 * s), 0.30 * s, 20, 160, width=0.075 * s,
                       fc=color, ec="none", alpha=0.55, zorder=z + 1))
    a = np.deg2rad(122.0)
    ax.plot([x, x + 0.26 * s * np.cos(a)], [y - 0.10 * s, y - 0.10 * s + 0.26 * s * np.sin(a)],
            color=color, lw=2.2 * s, solid_capstyle="round", zorder=z + 2)
    ax.add_patch(Circle((x, y - 0.10 * s), 0.055 * s, fc=color, ec="none", zorder=z + 3))


def sliders(ax, x, y, s=1.0, color=SLATE, z=5):
    """Refine: two tuning sliders."""
    ax.add_patch(Circle((x, y), 0.46 * s, fc=_tint(color, 0.30), ec=color,
                        lw=1.7 * s, zorder=z))
    for i, (yy, kx) in enumerate([(0.12, -0.06), (-0.12, 0.10)]):
        ax.plot([x - 0.24 * s, x + 0.24 * s], [y + yy * s, y + yy * s],
                color=color, lw=1.7 * s, solid_capstyle="round", zorder=z + 1)
        ax.add_patch(Circle((x + kx * s, y + yy * s), 0.075 * s, fc="white",
                            ec=color, lw=1.5 * s, zorder=z + 2))


def chip(ax, x, y, s=1.0, color=RED, text=None, z=5):
    """Controller: CPU chip with pins."""
    w = 0.88 * s
    ax.add_patch(FancyBboxPatch((x - w / 2, y - w / 2), w, w,
                 boxstyle="round,pad=0,rounding_size=0.09", fc=_tint(color, 0.30),
                 ec=color, lw=1.8 * s, zorder=z))
    ax.add_patch(FancyBboxPatch((x - w / 4, y - w / 4), w / 2, w / 2,
                 boxstyle="round,pad=0,rounding_size=0.05", fc=color, ec="none",
                 zorder=z + 1))
    for i in (-1, 0, 1):
        o = i * 0.22 * s
        ax.plot([x + o, x + o], [y + w / 2, y + w / 2 + 0.15 * s], color=color,
                lw=1.9 * s, solid_capstyle="round", zorder=z - 1)
        ax.plot([x + o, x + o], [y - w / 2, y - w / 2 - 0.15 * s], color=color,
                lw=1.9 * s, solid_capstyle="round", zorder=z - 1)
        ax.plot([x - w / 2 - 0.15 * s, x - w / 2], [y + o, y + o], color=color,
                lw=1.9 * s, solid_capstyle="round", zorder=z - 1)
        ax.plot([x + w / 2, x + w / 2 + 0.15 * s], [y + o, y + o], color=color,
                lw=1.9 * s, solid_capstyle="round", zorder=z - 1)
    if text:
        ax.text(x, y, text, ha="center", va="center", color="white",
                fontsize=6.5 * s + 2, fontweight="bold", zorder=z + 2)


def lock(ax, x, y, s=1.0, color=PURPLE, open_=False, z=5):
    """Quarantine: padlock (open_ = reversible / reinstated)."""
    ax.add_patch(FancyBboxPatch((x - 0.30 * s, y - 0.34 * s), 0.60 * s, 0.52 * s,
                 boxstyle="round,pad=0,rounding_size=0.07", fc=_tint(color, 0.30),
                 ec=color, lw=1.7 * s, zorder=z + 1))
    if open_:
        # shackle swung up and to the right, right leg lifted clear of the body
        sx, sy = x + 0.26 * s, y + 0.30 * s
        ax.add_patch(Wedge((sx, sy), 0.20 * s, 20, 200, width=0.075 * s,
                           fc="none", ec=color, lw=1.9 * s, zorder=z))
        ax.plot([sx - 0.19 * s, sx - 0.19 * s], [sy + 0.07 * s, y + 0.14 * s],
                color=color, lw=1.9 * s, solid_capstyle="round", zorder=z)
    else:
        ax.add_patch(Wedge((x, y + 0.18 * s), 0.20 * s, 0, 180, width=0.075 * s,
                           fc="none", ec=color, lw=1.9 * s, zorder=z))
        for lx in (-0.20, 0.20):
            ax.plot([x + lx * s, x + lx * s], [y + 0.18 * s, y + 0.02 * s],
                    color=color, lw=1.9 * s, solid_capstyle="round", zorder=z)
    ax.add_patch(Circle((x, y - 0.06 * s), 0.055 * s, fc=color, ec="none", zorder=z + 2))


def trust_dial(ax, x, y, s=1.0, color=PURPLE, frac=0.72, z=5):
    """Trust state: ring gauge filled to `frac`."""
    ax.add_patch(Circle((x, y), 0.44 * s, fc="white", ec="#d6dde3", lw=1.2 * s, zorder=z))
    ax.add_patch(Wedge((x, y), 0.44 * s, 90, 90 + 360 * frac, width=0.13 * s,
                       fc=color, ec="none", zorder=z + 1))
    ax.add_patch(Circle((x, y), 0.30 * s, fc=_tint(color, 0.30), ec="none", zorder=z + 2))
    ax.text(x, y, "T", ha="center", va="center", fontsize=7.5 * s + 2,
            fontweight="bold", color=color, zorder=z + 3)


def chart_card(ax, x, y, s=1.0, color=GREEN, z=5):
    """Resilience monitor: card with a dip-and-recover curve."""
    w, h = 1.0 * s, 0.78 * s
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                 boxstyle="round,pad=0,rounding_size=0.07", fc="white", ec=color,
                 lw=1.7 * s, zorder=z))
    xs = np.linspace(x - w / 2 + 0.11 * s, x + w / 2 - 0.11 * s, 60)
    t = np.linspace(0, 1, 60)
    ys = y + h / 2 - 0.20 * s - 0.42 * s * np.exp(-((t - 0.34) ** 2) / 0.006) \
        * (1 - np.clip((t - 0.34) * 3.2, 0, 1))
    ys = np.minimum(ys, y + h / 2 - 0.20 * s)
    ax.plot(xs, ys, color=color, lw=1.9 * s, zorder=z + 1, solid_capstyle="round")
    ax.plot([x - w / 2 + 0.09 * s, x + w / 2 - 0.09 * s],
            [y - h / 2 + 0.11 * s, y - h / 2 + 0.11 * s], color="#c9d2d9",
            lw=1.1 * s, zorder=z + 1)


def packet(ax, x, y, s=1.0, color=BLUE, kind="I", z=6):
    """A named packet: small tag with I (Interest) or D (Data)."""
    w, h = 0.46 * s, 0.30 * s
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                 boxstyle="round,pad=0,rounding_size=0.05", fc="white", ec=color,
                 lw=1.4 * s, zorder=z))
    ax.text(x, y, kind, ha="center", va="center", fontsize=6.0 * s + 2.2,
            fontweight="bold", color=color, zorder=z + 1)


def _cell(ax, cx, cy, txt, max_w, size, **kw):
    """Draw a table cell, shrinking it until it fits its column."""
    fig = ax.figure
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    t = ax.text(cx, cy, txt, fontsize=size, **kw)
    while size > 5.5:
        bb = t.get_window_extent(renderer=r)
        if (inv.transform((bb.x1, bb.y0))[0]
                - inv.transform((bb.x0, bb.y0))[0]) <= max_w:
            break
        size -= 0.4
        t.set_fontsize(size)
    return t


def ndn_table_rows(ax, x, y, w, h, kind, color, headers, rows, footer=None,
                   fs=13.0, fracs=None, z=4):
    """A populated NDN data-structure card: title band, column headers, data
    rows, optional footer note.

    `rows` entries may carry a trailing flag to tint the row: a tuple whose last
    element is "bad" is drawn in the card color (an attacker-planted entry),
    "ok" is drawn normally. This lets one card show, at a glance, honest state
    next to what the attack injected.
    """
    x0, y0 = x - w / 2, y - h / 2
    ax.add_patch(Ellipse((x + 0.05, y0 - 0.06), w * 0.92, 0.12, fc=SHADOW,
                         ec="none", alpha=0.28, zorder=z - 1))
    ax.add_patch(FancyBboxPatch((x0, y0), w, h,
                 boxstyle="round,pad=0,rounding_size=0.09", fc="#ffffff",
                 ec=color, lw=1.8, zorder=z))
    # title band
    band = 0.40
    ax.add_patch(FancyBboxPatch((x0, y0 + h - band), w, band,
                 boxstyle="round,pad=0,rounding_size=0.09", fc=color, ec=color,
                 lw=1.0, zorder=z + 1))
    ax.add_patch(Rectangle((x0, y0 + h - band - 0.09), w, 0.14, fc=color,
                 ec="none", zorder=z + 1))
    ax.text(x, y0 + h - band / 2 - 0.02, kind, ha="center", va="center",
            color="white", fontsize=fs + 2.6, fontweight="bold", zorder=z + 3)

    ncol = len(headers)
    # column x-centres: the caller may tune these, since a "Signer" column needs
    # far more room than a "Face" column.
    if fracs is None:
        fracs = ([0.44, 0.22, 0.34] if ncol == 3 else
                 [0.62, 0.38] if ncol == 2 else [1.0 / ncol] * ncol)
    edges, acc = [], 0.0
    for f in fracs:
        edges.append((acc, acc + f)); acc += f
    cxs = [x0 + 0.10 + (a + b) / 2 * (w - 0.20) for a, b in edges]
    cws = [(b - a) * (w - 0.20) - 0.08 for a, b in edges]

    foot_h = 0.34 if footer else 0.0
    top = y0 + h - band - 0.16
    bot = y0 + foot_h + 0.10
    nrow = len(rows) + 1                      # + header row
    dy = (top - bot) / nrow

    # header row
    hy = top - dy / 2
    ax.add_patch(Rectangle((x0 + 0.06, hy - dy / 2), w - 0.12, dy,
                 fc=_tint(color, 0.30), ec="none", zorder=z + 1))
    for cx, cw, htxt in zip(cxs, cws, headers):
        _cell(ax, cx, hy, htxt, cw, fs - 0.6, ha="center", va="center",
              fontweight="bold", color=color, zorder=z + 3)
    # data rows
    for i, row in enumerate(rows):
        ry = top - dy * (i + 1) - dy / 2
        flag = row[-1] if row[-1] in ("ok", "bad") else "ok"
        cells = row[:-1] if row[-1] in ("ok", "bad") else row
        if flag == "bad":
            ax.add_patch(Rectangle((x0 + 0.06, ry - dy / 2), w - 0.12, dy,
                         fc=_tint(color, 0.55), ec="none", zorder=z + 1))
        else:
            ax.add_patch(Rectangle((x0 + 0.06, ry - dy / 2), w - 0.12, dy,
                         fc="#f7f9fa" if i % 2 else "#ffffff", ec="none", zorder=z + 1))
        for cx, cw, txt in zip(cxs, cws, cells):
            _cell(ax, cx, ry, txt, cw, fs - 0.4, ha="center", va="center",
                  color=(color if flag == "bad" else "#3d4d5a"),
                  fontweight=("bold" if flag == "bad" else "normal"),
                  zorder=z + 3)
    if footer:
        ax.add_patch(Rectangle((x0 + 0.06, y0 + 0.06), w - 0.12, foot_h - 0.04,
                     fc=_tint(color, 0.40), ec="none", zorder=z + 1))
        ax.text(x, y0 + 0.06 + (foot_h - 0.04) / 2, footer, ha="center",
                va="center", fontsize=fs - 1.4, style="italic", color=color,
                zorder=z + 3)
