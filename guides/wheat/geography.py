"""Count classified wheat cells on each side of the D1 boundary, at the delivered 30 m scale.

Source and definitions are in README.md. This optional step needs the pinned geospatial
packages, the 2025 crop layer TIFF and three public archives. It runs locally.
"""

import csv
import math
import os

os.environ["PROJ_NETWORK"] = "OFF"

import numpy as np
import pyproj
import rasterio as rio
from rasterio.features import rasterize
from rasterio.windows import Window
import shapefile
import shapely as sh
from shapely.geometry import shape

STATES = {"27": "MN", "30": "MT", "38": "ND", "46": "SD"}
MAPS = ("20260324", "20260331")
WHEAT = (22, 23, 24)
DOUBLE = (26, 225, 230, 234, 236, 238)
GRID = rio.Affine(30, 0, -2417835, 0, -30, 3321225)
SQ_MI = 1609.344**2
LABELS = ("durum", "spring", "winter", "double")
REGION = sh.box(-118, 41, -88, 51)
COUNTY_FILE = "counties.zip"


def projection(source, *, densify=False):
    trans = pyproj.Transformer.from_crs(source, 5070, always_xy=True)

    def convert(geom):
        # Preserve identical edges on either side of county lines.
        if densify:
            geom = sh.segmentize(geom, 0.01)
        return sh.transform(geom, trans.transform, interleaved=False)

    return convert


def counties(root):
    project = projection(4269)
    found = {}
    with shapefile.Reader(str(root / COUNTY_FILE)) as reader:
        for r in reader.iterRecords():
            if r.STATEFP not in STATES:
                continue
            assert r.GEOID == r.STATEFP + r.COUNTYFP and r.GEOID not in found
            geom = shape(reader.shape(r.oid).__geo_interface__)
            assert REGION.covers(geom), r.GEOID
            out = project(geom)
            if not out.is_valid:
                raise ValueError((r.GEOID, sh.is_valid_reason(out)))
            found[r.GEOID] = out
    assert len(found) == 262 and sh.coverage_is_valid(list(found.values()))
    return dict(sorted(found.items()))


def drought(root, day):
    """Union of moderate through exceptional drought. D0 alone is excluded."""
    project = projection(4326, densify=True)
    bands = {}
    with shapefile.Reader(str(root / (day + ".zip"))) as reader:
        for record in reader.iterShapeRecords():
            level = record.record.DM
            if not 1 <= level <= 4:
                continue
            assert level not in bands
            bands[level] = shape(record.shape.__geo_interface__).intersection(REGION)
    assert set(bands) == {1, 2, 3, 4}
    outline = project(sh.union_all(list(bands.values())))
    assert outline.is_valid
    return outline


def map_inputs(root):
    by_county = counties(root)
    masks = {day: drought(root, day) for day in MAPS}
    return by_county, masks


def outlines(by_county):
    """Simplified state outlines for display only. Keep the largest polygon per state."""
    states = [
        sh.coverage_union_all([g for code, g in by_county.items() if code.startswith(s)])
        for s in STATES
    ]
    if not sh.coverage_is_valid(states):
        raise ValueError("Census boundaries do not fit together")
    borders = {}
    for name, geom in zip(STATES.values(), sh.coverage_simplify(states, 2200), strict=True):
        main = max(sh.get_parts(geom), key=lambda g: g.area)
        if main.area < 0.999 * geom.area:
            raise ValueError(f"Missing main outline for {name}")
        borders[name] = [[round(x), round(y)] for x, y in main.exterior.coords]
    return borders


def audit_areas(by_county, masks):
    """Validate area shares independently of the raster grid."""
    result = {}
    for prefix, state in STATES.items():
        parts = [p for id_, p in by_county.items() if id_.startswith(prefix)]
        area = sum(p.area for p in parts)
        for date, d1 in masks.items():
            inside = sum(p.intersection(d1).area for p in parts)
            result[(state, date)] = (area / SQ_MI, inside / SQ_MI, 100 * inside / area)
    return result


def tally(dataset, by_county, masks, report=False):
    """Assign a cell once, by its center. Integer IDs follow ascending Census codes."""
    if (
        dataset.shape != (105432, 160171)
        or dataset.transform != GRID
        or dataset.crs != rio.CRS.from_epsg(5070)
    ):
        raise ValueError(
            "Expected USDA’s 2025 conterminous 30 m product on the original Albers grid"
        )
    assert dataset.count == 1 and dataset.dtypes == ("uint8",)
    keys, shapes = zip(*by_county.items())
    size = len(keys)
    tree = sh.STRtree(shapes)
    left, bottom, right, top = sh.total_bounds(shapes)
    col0, row0 = (~GRID) * (left, top)
    col1, row1 = (~GRID) * (right, bottom)
    # One raster row of tiles at a time, split across columns to bound memory use.
    edge = 512
    x0, x1 = edge * math.floor(col0 / edge), edge * math.ceil(col1 / edge)
    y0, y1 = edge * math.floor(row0 / edge), edge * math.ceil(row1 / edge)
    assert x0 > 1 and y0 > 1 and x1 < dataset.width and y1 < dataset.height
    totals = np.zeros((size + 1, 1 + len(LABELS)), dtype=np.int64)
    counts = np.zeros((len(MAPS), size + 1, 1 + len(LABELS)), dtype=np.int64)
    # Hold locations fixed and compare four 60 m subgrids and four one-cell shifts.
    subgrid = np.zeros((1 + len(MAPS), 4), dtype=np.int64)
    offset = np.zeros((len(MAPS), 4), dtype=np.int64)
    joint = np.zeros((size + 1, 4), dtype=np.int64)
    tiles = []
    code = np.zeros(256, dtype=np.uint8)
    code[list(WHEAT)] = [1, 2, 3]
    code[list(DOUBLE)] = 4
    step = 8192
    for row in range(y0, y1, edge):
        if report and (row - y0) % (edge * 8) == 0:
            print("Block row", (row - y0) // edge + 1, "of", (y1 - y0) // edge, flush=True)
        for col in range(x0, x1, step):
            w = min(x1 - col, step)
            win = Window(col, row, w, edge)
            transform = dataset.window_transform(win)
            extent = sh.box(*dataset.window_bounds(win))
            ids = sorted(tree.query(extent, predicate="intersects"))
            if not ids:
                continue
            # Clip before burning. The halo keeps the target cells off cut lines.
            box = sh.box(*(np.array(extent.bounds) + [-90, -90, 90, 90]))
            local = [(sh.intersection(shapes[i], box), int(i + 1)) for i in ids]
            gid = rasterize(
                local,
                (edge, w),
                transform=transform,
                dtype="uint16",
                all_touched=False,
                skip_invalid=False,
            )
            inside = gid > 0
            if not inside.any():
                continue
            totals[:, 0] += np.bincount(gid[inside], minlength=size + 1)
            group = code[dataset.read(1, window=win)]
            iy, ix = np.nonzero(inside & (group > 0))
            bucket = 4 * gid[iy, ix].astype(np.int32) + group[iy, ix] - 1
            totals[:, 1:] += np.bincount(bucket, minlength=(size + 1) * 4).reshape(size + 1, 4)
            primary = group[iy, ix] <= 3
            y, x = iy[primary] + 1, ix[primary] + 1
            phase = 2 * ((row + y - 1) % 2) + (col + x - 1) % 2
            subgrid[0] += np.bincount(phase, minlength=4)
            # The chart uses 15.36 km squares on the source grid. Each square can
            # contain both groups. Count first, aggregate for display only.
            winter = (group[y - 1, x - 1] == 3).astype(np.int64)
            tile_id = 2 * ((x - 1) // edge) + winter
            tile = np.zeros((1 + len(MAPS), w // edge, 2), dtype=np.int64)
            tile[0] = np.bincount(tile_id, minlength=2 * w // edge).reshape(-1, 2)
            status = np.zeros(len(y), dtype=np.int32)
            for j, day in enumerate(MAPS):
                geom = masks[day].intersection(box)
                if geom.is_empty or geom.area == 0:
                    continue
                padded = rasterize(
                    [(geom, 1)],
                    (edge + 2, w + 2),
                    dtype="uint8",
                    transform=transform * rio.Affine.translation(-1, -1),
                    all_touched=False,
                    skip_invalid=False,
                )
                dry = padded[1:-1, 1:-1].view(np.bool_)
                counts[j, :, 0] += np.bincount(gid[dry & inside], minlength=size + 1)
                tagged = bucket[dry[iy, ix]]
                counts[j, :, 1:] += np.bincount(tagged, minlength=(size + 1) * 4).reshape(
                    size + 1, 4
                )
                hit = padded[y, x] > 0
                subgrid[j + 1] += np.bincount(phase[hit], minlength=4)
                tile[j + 1] = np.bincount(tile_id[hit], minlength=2 * w // edge).reshape(-1, 2)
                status[hit] += 1 << j
                for k, (dy, dx) in enumerate([(-1, 0), (1, 0), (0, -1), (0, 1)]):
                    offset[j, k] += np.count_nonzero(padded[y + dy, x + dx])
            pair = 4 * gid[y - 1, x - 1].astype(np.int32) + status
            joint += np.bincount(pair, minlength=(size + 1) * 4).reshape(size + 1, 4)
            for k in range(w // edge):
                if not tile[0, k].any():
                    continue
                entry = dict(row=row // edge, col=col // edge + k)
                for j, start in enumerate(("", MAPS[0] + "_", MAPS[1] + "_")):
                    entry[start + "spring_durum"] = int(tile[j, k, 0])
                    entry[start + "winter"] = int(tile[j, k, 1])
                tiles.append(entry)
    assert not totals[0].any() and not counts[:, 0].any()
    assert (counts <= totals).all() and (totals[:, 0] >= totals[:, 1:].sum(axis=1)).all()
    assert subgrid[0].sum() == totals[:, 1:4].sum()
    assert (subgrid[1:].sum(axis=1) == counts[:, :, 1:4].sum(axis=(1, 2))).all()
    assert (joint.sum(axis=1) == totals[:, 1:4].sum(axis=1)).all()
    for i, block in enumerate([totals, *counts]):
        start = MAPS[i - 1] + "_" if i else ""
        assert sum(r[start + "winter"] for r in tiles) == block[:, 3].sum()
        assert sum(r[start + "spring_durum"] for r in tiles) == block[:, 1:3].sum()
        if i:
            assert (joint[:, i] + joint[:, 3] == block[:, 1:4].sum(axis=1)).all()
    # Area of one 30 m equal-area cell is 900 square meters.
    assert abs(totals[:, 0].sum() * 900 / sum(p.area for p in shapes) - 1) < 0.0001
    data = []
    for ix, key in enumerate(keys, 1):
        row = {"county": key}
        for j, label in enumerate(("cells",) + LABELS):
            row[label] = int(totals[ix, j])
            for i, day in enumerate(MAPS):
                row[day + "_" + label] = int(counts[i, ix, j])
        row["wheat_both_dates"] = int(joint[ix, 3])
        data.append(row)
    checks = dict(phase=subgrid.tolist(), shifts=offset.tolist())
    return data, checks, tiles


def overlay(root, tif, report=False):
    by_county, masks = map_inputs(root)
    with (
        rio.Env(GDAL_NUM_THREADS="1", GDAL_CACHEMAX=64 * 1024**2, PROJ_NETWORK="OFF"),
        rio.open(tif) as dataset,
    ):
        data, checks, tiles = tally(dataset, by_county, masks, report)
    return data, checks, tiles, outlines(by_county)


def save(target, data):
    with target.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, list(data[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(data)
