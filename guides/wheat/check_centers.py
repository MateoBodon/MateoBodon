"""Check four whole counties using point-in-polygon in the original coordinate systems.

Optional, after 'python3 rebuild.py maps FOLDER'. Uses the same pinned public inputs.
Check crop labels and both weeks directly, including transitions for the three primary
classes. The all-area differences are reported because boundary segments in the original
and projected coordinates follow slightly different paths between vertices.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.windows import Window
import shapefile
import shapely
from shapely.geometry import shape

from rebuild import verify

HERE = Path(__file__).resolve().parent
PICK = ("27081", "30065", "38075", "46065")  # Lincoln, Musselshell, Renville, Hughes
DAYS = ("20260324", "20260331")
CROPS = {"durum": [22], "spring": [23], "winter": [24], "double": [26, 225, 230, 234, 236, 238]}


def load(source):
    with shapefile.Reader(str(source / "counties.zip")) as reader:
        counties = {
            r.GEOID: shape(reader.shape(r.oid).__geo_interface__)
            for r in reader.iterRecords()
            if r.GEOID in PICK
        }
    masks = {}
    for day in DAYS:
        with shapefile.Reader(str(source / (day + ".zip"))) as reader:
            masks[day] = [
                shape(r.shape.__geo_interface__)
                for r in reader.iterShapeRecords()
                if r.record.DM in (1, 2, 3, 4)
            ]
        assert len(masks[day]) == 4
    assert set(counties) == set(PICK)
    for geom in [*counties.values(), *masks[DAYS[0]], *masks[DAYS[1]]]:
        shapely.prepare(geom)
    return counties, masks


def windows(src, counties):
    # Original census vertices alone define a bounding window. Read in archive order.
    tasks = {}
    into = Transformer.from_crs(4269, src.crs, always_xy=True)
    assert src.block_shapes == [(512, 512)]
    for key, geom in counties.items():
        vertices = shapely.get_coordinates(geom)
        x, y = into.transform(*vertices.T)
        r, c = rasterio.transform.rowcol(src.transform, x, y)
        for i in range((min(r) - 1) // 512, (max(r) + 1) // 512 + 1):
            for j in range((min(c) - 1) // 512, (max(c) + 1) // 512 + 1):
                tasks.setdefault((i, j), []).append(key)
    for (i, j), keys in sorted(tasks.items()):
        yield Window(512 * j, 512 * i, 512, 512), keys


def inspect(source, src):
    counties, masks = load(source)
    to_county = Transformer.from_crs(src.crs, 4269, always_xy=True)
    to_drought = Transformer.from_crs(src.crs, 4326, always_xy=True)
    with (HERE / "data" / "cells.csv").open(encoding="utf-8", newline="") as f:
        data = {
            r["county"]: {k: int(v) for k, v in r.items() if k != "county"}
            for r in csv.DictReader(f)
            if r["county"] in PICK
        }
    observed = {k: dict.fromkeys(data[k], 0) for k in PICK}
    for win, keys in windows(src, counties):
        stack = src.read(1, window=win)
        i, j = np.indices(stack.shape)
        x, y = src.window_transform(win) * (j + 0.5, i + 0.5)
        lon, lat = to_county.transform(x, y)
        for k in keys:
            keep = shapely.contains_xy(counties[k], lon, lat)
            if not keep.any():
                continue
            count = observed[k]
            subset = stack[keep]
            tags = {crop: np.isin(subset, labels) for crop, labels in CROPS.items()}
            count["cells"] += subset.size
            for name, match in tags.items():
                count[name] += int(match.sum())
            xy = to_drought.transform(x[keep], y[keep])
            common = tags["winter"] | tags["spring"] | tags["durum"]
            for day, levels in masks.items():
                hit = np.logical_or.reduce([shapely.contains_xy(g, *xy) for g in levels])
                common &= hit
                count[day + "_cells"] += int(hit.sum())
                for name, match in tags.items():
                    count[day + "_" + name] += int((match & hit).sum())
            count["wheat_both_dates"] += int(common.sum())
    # Reference differences from separately decoded TIFF blocks. Any change deserves
    # a look even if counts happen to move closer to the projected geometry.
    expected = {
        "30065": {"cells": 6, "20260324_cells": 2, "20260331_cells": 3},
        "38075": {"cells": -13},
    }
    for k in PICK:
        delta = {
            field: v - data[k][field] for field, v in observed[k].items() if v != data[k][field]
        }
        print(k, "center count differences", delta)
        assert delta == expected.get(k, {}), "Review crop counts and boundary conventions"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    source = parser.parse_args().directory.expanduser().resolve()
    if not __debug__:
        parser.error("Enable assertions for verification")
    for name, spec in json.loads((HERE / "sources.json").read_text()).items():
        if spec["group"] == "maps":
            verify(source / name, spec)
    tif = "/vsizip/" + (source / "source25.zip").as_posix() + "/2025_30m_cdls.tif"
    with rasterio.Env(GDAL_NUM_THREADS="1", GDAL_CACHEMAX=32 * 1024**2, PROJ_NETWORK="OFF"):
        with rasterio.open(tif) as src:
            inspect(source, src)
