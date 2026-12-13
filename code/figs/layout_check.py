"""Layout checks for the schematic figures: text/text overlap, text crossed by an
arrow, text spilling out of its box. Run after drawing, before saving."""
import numpy as np
from matplotlib.patches import FancyArrowPatch
from matplotlib.text import Text


def _bb(t, r):
    return t.get_window_extent(renderer=r).expanded(1.02, 1.04)


def check(fig, ax, owned=(), pad_px=1.5):
    """owned: iterable of (Text, (x0, y0, x1, y1) in data units) that must stay inside the box."""
    fig.canvas.draw(); r = fig.canvas.get_renderer()
    texts = [t for t in ax.texts if t.get_text().strip() and t.get_visible()]
    bbs = [_bb(t, r) for t in texts]
    problems = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if bbs[i].overlaps(bbs[j]):
                problems.append(f"text overlap: {texts[i].get_text()!r} / {texts[j].get_text()!r}")
    arrows = [p for p in ax.patches if isinstance(p, FancyArrowPatch)]
    for a in arrows:
        path = a.get_path().transformed(a.get_transform()) if a.get_transform() else a.get_path()
        verts = path.interpolated(60).vertices
        for t, b in zip(texts, bbs):
            if getattr(t, "_arrow_ok", False):
                continue
            inside = (verts[:, 0] > b.x0 + pad_px) & (verts[:, 0] < b.x1 - pad_px) & \
                     (verts[:, 1] > b.y0 + pad_px) & (verts[:, 1] < b.y1 - pad_px)
            if inside.any():
                problems.append(f"arrow crosses text: {t.get_text()!r}")
    for t, (x0, y0, x1, y1) in owned:
        b = t.get_window_extent(renderer=r)
        (px0, py0), (px1, py1) = ax.transData.transform([(x0, y0), (x1, y1)])
        if b.x0 < px0 + pad_px or b.x1 > px1 - pad_px or b.y0 < py0 + pad_px or b.y1 > py1 - pad_px:
            problems.append(f"text outside its box: {t.get_text()!r}")
    fb = fig.bbox
    for t, b in zip(texts, bbs):
        if b.x0 < fb.x0 or b.x1 > fb.x1 or b.y0 < fb.y0 or b.y1 > fb.y1:
            problems.append(f"text outside figure: {t.get_text()!r}")
    return problems
