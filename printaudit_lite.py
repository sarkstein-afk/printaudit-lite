#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PrintAudit Lite (MIT Open-Source Edition)
Zero-dependency Python 3.8+ Binary/ASCII STL Watertight, Volume & Bambu Bed-Fit Checker.

For multi-object .3MF batch plate auditing, >45-deg overhang analysis, CSV/JSON pricing exports,
and the offline drag-and-drop browser 3D Print Farm Profit Calculator, see PrintAudit Pro:
  https://sarkstein-afk.github.io/xuanchuang-3d-studio/
"""
import argparse
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path


def _q(v):
    return (int(round(v[0] * 10000)), int(round(v[1] * 10000)), int(round(v[2] * 10000)))


def parse_stl(path: Path):
    data = path.read_bytes()
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + n * 50 == len(data):
            unpack = struct.Struct("<12fH").unpack_from
            tris, off = [], 84
            for _ in range(n):
                vals = unpack(data, off)
                off += 50
                tris.append(((vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]), (vals[9], vals[10], vals[11])))
            return tris
    tris, cur = [], []
    for line in data.decode("utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            p = s.split()
            if len(p) >= 4:
                cur.append((float(p[1]), float(p[2]), float(p[3])))
                if len(cur) == 3:
                    tris.append(tuple(cur))
                    cur = []
    return tris


def inspect_stl(path: Path) -> dict:
    tris = parse_stl(path)
    if not tris:
        return {"file": path.name, "error": "Empty STL", "watertight": False}
    xn = yn = zn = float("inf")
    xx = yx = zx = float("-inf")
    v6 = 0.0
    edges = defaultdict(int)
    for a, b, c in tris:
        for x, y, z in (a, b, c):
            xn, xx = min(xn, x), max(xx, x)
            yn, yx = min(yn, y), max(yx, y)
            zn, zx = min(zn, z), max(zx, z)
        v6 += a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2]) + a[2]*(b[0]*c[1]-b[1]*c[0])
        qa, qb, qc = _q(a), _q(b), _q(c)
        for u, w in ((qa, qb), (qb, qc), (qc, qa)):
            if u != w:
                edges[(u, w) if u < w else (w, u)] += 1
    boundary = sum(1 for c in edges.values() if c == 1)
    non_manifold = sum(1 for c in edges.values() if c > 2)
    dx, dy, dz = xx - xn, yx - yn, zx - zn
    vol_cm3 = v6 / 6000.0
    return {
        "file": path.name,
        "triangles": len(tris),
        "bbox_mm": [round(dx, 2), round(dy, 2), round(dz, 2)],
        "volume_cm3": round(abs(vol_cm3), 2),
        "boundary_edges": boundary,
        "non_manifold_edges": non_manifold,
        "watertight": boundary == 0 and non_manifold == 0 and vol_cm3 > 0,
        "fits_bambu_a1_mini_180": dx <= 170 and dy <= 170 and dz <= 180,
        "fits_bambu_256": dx <= 246 and dy <= 246 and dz <= 256,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="PrintAudit Lite — Zero-dependency STL Watertight & Bambu Bed-Fit Checker")
    p.add_argument("stl", help="Path to .stl file")
    args = p.parse_args(argv)
    rep = inspect_stl(Path(args.stl))
    print(json.dumps(rep, indent=2))
    return 0 if rep.get("watertight") else 2


if __name__ == "__main__":
    sys.exit(main())
