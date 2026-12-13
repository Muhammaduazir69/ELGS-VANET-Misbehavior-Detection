#!/usr/bin/env python3
"""Building blocks for the urban-propagation variant.

OpenStreetMap maps almost no building footprints in downtown Jubail, so the
blocks are derived from the road network itself: every face of the planar road
graph is a city block, inset from the road centerlines by a setback (half the
carriageway plus sidewalk). Faces larger than MAX_BLOCK are left open, since in
the crop they are highway interchanges, open lots and industrial yards rather
than built-up blocks. The blocks are written as Veins obstacles (Sommer et al.
2011 parameters) in OMNeT++ playground coordinates.
"""
import os, sys, json
import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union, polygonize
sys.path.append("/usr/local/share/sumo/tools")
import sumolib

HERE = os.path.dirname(os.path.abspath(__file__))
SETBACK = 12.0          # m from road centerline to facade
MIN_BLOCK = 400.0       # m^2 after inset
MAX_BLOCK = 60000.0     # m^2 before inset; larger faces are open land
MIN_COMPACT = 0.3       # isoperimetric ratio; medians and ramp loops fall below
MARGIN = 25.0           # Veins playground margin used by TraCI


def main():
    net = sumolib.net.readNet(os.path.join(HERE, "sumo", "jubail_dt.net.xml"))
    xmin, ymin, xmax, ymax = net.getBoundary()
    # snap each edge to its junction centers so the road graph closes into faces
    lines = [LineString([e.getFromNode().getCoord()] + list(e.getShape()) + [e.getToNode().getCoord()])
             for e in net.getEdges()]
    faces = list(polygonize(unary_union(lines)))
    blocks, open_area = [], 0.0
    for f in faces:
        if f.area > MAX_BLOCK:
            open_area += f.area; continue
        if 4 * np.pi * f.area / f.length ** 2 < MIN_COMPACT:
            continue  # sliver between carriageways or interchange ramps, not a block
        b = f.buffer(-SETBACK, join_style=2)
        for p in (getattr(b, "geoms", None) or [b]):
            if p.is_empty or p.area < MIN_BLOCK:
                continue
            blocks.append(p.simplify(1.0))
    out = ['<obstacles>', '  <type id="building" db-per-cut="9" db-per-meter="0.4" />']
    for i, p in enumerate(blocks):
        pts = [(x - xmin + MARGIN, (ymax - y) + MARGIN) for x, y in list(p.exterior.coords)[:-1]]
        out.append(f'  <poly id="b{i}" type="building" color="#F00" shape="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" />')
    out.append('</obstacles>')
    open(os.path.join(HERE, "ppmd", "simulations", "buildings.xml"), "w").write("\n".join(out) + "\n")
    area = (xmax - xmin) * (ymax - ymin)
    st = dict(blocks=len(blocks), built_m2=float(sum(p.area for p in blocks)),
              built_share=float(sum(p.area for p in blocks) / area), faces=len(faces),
              median_block_m2=float(np.median([p.area for p in blocks])), setback_m=SETBACK)
    json.dump(st, open(os.path.join(HERE, "..", "..", "data", "buildings_stats.json"), "w"), indent=1)
    # SUMO-coordinate copy for the map figure
    json.dump([list(p.exterior.coords) for p in blocks], open(os.path.join(HERE, "sumo", "buildings_sumo.json"), "w"))
    print(st)


if __name__ == "__main__":
    main()
