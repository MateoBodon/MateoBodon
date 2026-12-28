"""Optional. Reconcile the compact inputs to the pinned public releases, offline by default."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from time import sleep
from urllib.request import Request, urlopen

import reporting

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SEGMENT = 16 * 1024**2


def verify(path, spec):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != spec["bytes"]:
        raise ValueError(f"Unexpected file or size for {path.name}")
    with path.open("rb") as f:
        found = hashlib.file_digest(f, "sha256").hexdigest()
    if found != spec["sha256"]:
        raise ValueError(f"The file differs from the study version of {path.name}")


def transfer(path, spec, out):
    size, url = spec["bytes"], spec["url"]
    headers = {"User-Agent": "Wheat-geography-reproduction/1", "Accept-Encoding": "identity"}
    amount = 2 * 1024**2 if path.name.startswith("jan") else SEGMENT
    if path.suffix == ".json":
        headers["Accept"] = "application/json"
    while out.tell() < size:
        start = out.tell()
        end = min(start + amount, size) - 1
        if size > amount:
            headers["Range"] = f"bytes={start}-{end}"
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers=headers), timeout=90) as response:
                    if response.geturl() != url:
                        raise ValueError(f"Source moved for {path.name}")
                    if response.status == 206:
                        if response.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                            raise ValueError(f"Range mismatch for {path.name}")
                    elif response.status == 200 and start == 0:
                        end = size - 1
                    else:
                        raise ValueError(
                            f"Download {path.name} from the cited release and omit --fetch"
                        )
                    remaining = end - start + 1
                    while remaining:
                        block = response.read(min(1024**2, remaining))
                        if not block:
                            raise OSError(f"Truncated download for {path.name}")
                        out.write(block)
                        remaining -= len(block)
                    if response.read(1):
                        raise ValueError(f"Source grew for {path.name}")
                break
            except OSError:
                if attempt == 2:
                    raise
                out.seek(start)
                out.truncate()
                end = min(start + amount, size) - 1
                sleep(2**attempt)


def fetch(path, spec):
    """Request only the published inputs. Reject changes and never replace a local file."""
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        temp = Path(tmp) / path.name
        with temp.open("xb") as out:
            transfer(path, spec, out)
        verify(temp, spec)
        os.link(temp, path)


def rebuild(group, root, online=False):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the replication")
    registry = json.loads((HERE / "sources.json").read_text())
    if online:
        root.mkdir(exist_ok=True, parents=True)
    for name, spec in registry.items():
        if spec["group"] != group:
            continue
        if name != Path(name).name or not spec["url"].startswith("https://"):
            raise ValueError("Unexpected entry in sources.json")
        path = root / name
        if not path.exists():
            if not online:
                raise FileNotFoundError(f"Missing {name}. See sources.json or run with --fetch")
            print(f"Fetching {name} ({spec['bytes']:,} bytes)", flush=True)
            fetch(path, spec)
        else:
            verify(path, spec)
    with tempfile.TemporaryDirectory() as scratch:
        new = Path(scratch)
        if group == "reports":
            reporting.summarize(root, new)
            outputs = ["states.csv", "counties.csv", "weights.csv"]
        else:
            import geography

            grids = "/vsizip/" + (root / "source25.zip").as_posix() + "/2025_30m_cdls.tif"
            data, checks, tiles, outlines = geography.overlay(root, grids, report=True)
            (new / "outlines.json").write_bytes(
                (json.dumps(outlines, separators=(",", ":")) + "\n").encode()
            )
            geography.save(new / "cells.csv", data)
            geography.save(new / "tiles.csv", tiles)
            (new / "sensitivity.json").write_bytes((json.dumps(checks, indent=2) + "\n").encode())
            outputs = ["cells.csv", "sensitivity.json", "tiles.csv", "outlines.json"]
        for name in outputs:
            observed = (new / name).read_bytes()
            if observed != (DATA / name).read_bytes():
                raise ValueError(
                    f"{name} differs. Computed SHA-256 {hashlib.sha256(observed).hexdigest()}"
                )
            print(name, "matches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["reports", "maps"])
    parser.add_argument("directory", type=Path, help="Folder for the original public files")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download missing files, about 44 MB for reports or 1.98 GB for maps",
    )
    args = parser.parse_args()
    rebuild(args.group, args.directory.expanduser().resolve(), args.fetch)


if __name__ == "__main__":
    main()
