"""Gate-parameter grids shared by calibration, the campaign driver and the analysis.

ELGS and PKI calibrate the SPRT level alpha on the same grid; GS calibrates its evidence
threshold. A 'stricter' gate is the next grid value that needs one more evidence alarm
(alpha values that need the same number of alarms are the same rule)."""
import math

ALPHA_GRID = [10.0 ** -k for k in range(3, 17)]          # 1e-3 ... 1e-16
TAU_GRID = [0.7, 0.8, 0.9, 0.95, 0.97, 0.98, 0.99, 0.995, 0.999]
BETA = 0.01


def alarms(d, alpha):
    """Evidence alarms the test needs to report, (moving, stationary) context."""
    up = math.log((1 - BETA) / alpha)
    return tuple(math.ceil(up / math.log(a / b)) for a, b in ((d["tpr"], d["fpr"]), (d["tpr_stat"], d["fpr_stat"])))


def stricter(sch, d):
    """Next gate setting after the calibrated one that is a genuinely different rule."""
    if sch == "GS":
        i = TAU_GRID.index(d["tau_evid"]); return TAU_GRID[min(i + 1, len(TAU_GRID) - 1)]
    a0 = alarms(d, d["alpha"])
    for a in ALPHA_GRID:
        if a < d["alpha"] and alarms(d, a) != a0:
            return a
    return ALPHA_GRID[-1]


def curve(sch, d):
    """Settings for the operating curve: one per distinct rule over the grid, plus GS thresholds."""
    if sch == "GS":
        return [t for t in (0.8, 0.9, 0.95, 0.98, 0.99, 0.999)]
    out, seen = [], set()
    for a in ALPHA_GRID:
        r = alarms(d, a)
        if r not in seen:
            seen.add(r); out.append(a)
    return out
