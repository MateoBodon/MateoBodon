"""Read the January Farm Service Agency summaries and U.S. Drought Monitor tables.

No Excel installation, formula evaluator or third-party modules required.
Inputs are agency releases, each pinned in sources.json. Units in the exported files are
square miles, percent (0–100) and reported acres, as named in the columns.
"""

from collections import defaultdict
from decimal import Decimal as D
import csv
from io import BytesIO
import json
import re
from xml.etree import ElementTree as xml
from zipfile import ZipFile


STATES = {
    "27": ("MN", "Minnesota", 87),
    "30": ("MT", "Montana", 56),
    "38": ("ND", "North Dakota", 53),
    "46": ("SD", "South Dakota", 66),
}
DAYS = ("20260324", "20260331")
# Keep both halves together. One of the two codes already matches the parent.
CROSSWALK = {
    "27111": ("East Otter Tail", "27111", "Otter Tail"),
    "27112": ("West Otter Tail", "27111", "Otter Tail"),
    "27119": ("East Polk", "27119", "Polk"),
    "27120": ("West Polk", "27119", "Polk"),
    "27137": ("North St. Louis", "27137", "Saint Louis"),
    "27138": ("South St. Louis", "27137", "Saint Louis"),
    "46113": ("Shannon", "46102", "Oglala Lakota"),
}


def write(path, records):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def drought(root):
    counties, states = {}, {}
    for prefix, (abbr, _, expected) in STATES.items():
        byday = defaultdict(dict)
        for row in json.loads((root / (abbr + "-counties.json")).read_bytes(), parse_float=D):
            day = row["mapDate"][:10].replace("-", "")
            key = row["fips"]
            assert key.startswith(prefix) and row["state"] == abbr
            assert row["statisticFormatID"] == 1 and key not in byday[day]
            assert (
                row["none"] >= 0
                and row["d0"] >= row["d1"] >= row["d2"] >= row["d3"] >= row["d4"] >= 0
            )
            label = row["county"].removesuffix(" County")
            byday[day][key] = row
            record = counties.setdefault(key, dict(county=key, state=abbr, name=label))
            assert label == record["name"]
            record[day + "_area_mi2"] = row["none"] + row["d0"]
            record[day + "_dry_mi2"] = row["d1"]
        assert set(byday) == set(DAYS)
        assert set(byday[DAYS[0]]) == set(byday[DAYS[1]]) and len(byday[DAYS[0]]) == expected
        out = states[prefix] = dict(code=prefix, state=abbr)
        for unit in ("area", "pct"):
            items = json.loads((root / (abbr + "-" + unit + ".json")).read_bytes(), parse_float=D)
            assert sorted(r["mapDate"][:10].replace("-", "") for r in items) == list(DAYS)
            for item in items:
                assert item["stateAbbreviation"] == abbr and item["statisticFormatID"] == 1
                day = item["mapDate"][:10].replace("-", "")
                if unit == "pct":
                    out[day + "_dry_pct"] = item["d1"]
                else:
                    group = list(byday[day].values())
                    for k in ("none", "d0", "d1"):
                        # County plus state rounding at a resolution of 0.01 sq mi.
                        assert abs(sum(r[k] for r in group) - item[k]) <= D("0.005") * (
                            len(group) + 1
                        )
                    out[day + "_area_mi2"] = item["none"] + item["d0"]
                    out[day + "_dry_mi2"] = item["d1"]
        for day in DAYS:
            ratio = 100 * out[day + "_dry_mi2"] / out[day + "_area_mi2"]
            assert abs(ratio - out[day + "_dry_pct"]) <= D("0.0051")
    return counties, states


def worksheet(z, name, strings):
    tabs = xml.fromstring(z.read("xl/workbook.xml")).findall(".//{*}sheet")
    identifier = next(
        v for t in tabs if t.get("name") == name for k, v in t.items() if k.endswith("}id")
    )
    rels = xml.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = next(s.get("Target") for s in rels if s.get("Id") == identifier)
    assert re.fullmatch(r"worksheets/sheet\d+\.xml", target)
    with z.open("xl/" + target) as raw:
        # Only the cached values are read. Clear processed rows to bound memory.
        for _, row in xml.iterparse(raw, events=["end"]):
            if not row.tag.endswith("}row"):
                continue
            values = {}
            for cell in row.findall("{*}c"):
                text = cell.findtext("{*}v", "")
                if not text:
                    continue
                col = cell.get("r").rstrip("0123456789")
                values[col] = strings[int(text)] if cell.get("t") == "s" else text
            row.clear()
            if values:
                yield values


def acreage(path, year, counties, result):
    with ZipFile(path) as outside:
        (book,) = outside.infolist()
        assert book.filename.endswith(".xlsx") and book.file_size < 30_000_000
        workbook = BytesIO(outside.read(book))
    with ZipFile(workbook) as z:
        text = xml.fromstring(z.read("xl/sharedStrings.xml"))
        strings = ["".join(e.itertext()) for e in text.findall("{*}si")]
        table = list(worksheet(z, "plant_and_fail", strings))
        header = next(r for r in table if r.get("A") == "Row Labels")
        wheat = next(col for col, crop in header.items() if crop == "WHEAT")
        expected = {
            r["A"]: D(r[wheat])
            for r in table
            if wheat in r and r.get("A") in {"Grand Total"} | {s[1] for s in STATES.values()}
        }
        reader = worksheet(z, "county_data", strings)
        assert str(year) in next(reader)["A"]
        headings = next(reader)
        assert headings["P"] == "Planted and Failed Acres"
        assert headings["K"] == "Planted Acres" and headings["M"] == "Failed Acres"
        totals, areas = defaultdict(D), defaultdict(D)
        for row in reader:
            assert (row.get("C") == "0011") == (row.get("G") == "WHEAT")
            if row.get("G") != "WHEAT":
                continue
            acres = D(row["K"]) + D(row["M"])
            assert abs(acres - D(row["P"])) < D(".000001") and acres >= 0
            totals["Grand Total"] += acres
            if row["A"] not in STATES:
                continue
            assert row["D"] == STATES[row["A"]][1]
            totals[row["D"]] += acres
            key, label = row["F"], row["E"]
            assert key == row["A"] + row["B"]
            original, target, county = CROSSWALK.get(key, (label, key, label))
            assert original == label
            assert (
                county.replace(".", "").lower()
                == counties[target]["name"].replace(".", "").lower()
            )
            data = result.setdefault(
                key, dict(fsa=key, name=label, county=target, acres_2024="", acres_2025="")
            )
            assert data["name"] == label and data["county"] == target
            areas[key] += acres
        assert set(totals) == set(expected) and len(expected) == 5
        for state, val in expected.items():
            assert abs(totals[state] - val) < D(".000001"), (state, year)
        for key, val in areas.items():
            result[key]["acres_" + str(year)] = format(val.quantize(D(".000001")), "f")


def summarize(root, dest):
    counties, states = drought(root)
    weights = {}
    for year in (2024, 2025):
        acreage(root / f"jan{year}.zip", year, counties, weights)
    for name, group in [("counties", counties), ("states", states), ("weights", weights)]:
        write(dest / (name + ".csv"), [group[k] for k in sorted(group)])
