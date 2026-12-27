"""Check a distributed copy of the infrared study. Uses only the Python standard library.

An integrity check detects local drift. To establish provenance, obtain the
manifest from the pinned source revision. Do not trust a substituted manifest.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(root=HERE):
    seen = set()
    manifest = (root / "SHA256SUMS").read_text(encoding="utf8").splitlines()
    if not manifest:
        raise ValueError("empty inventory")
    for line in manifest:
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_./-]+)", line)
        if not match:
            raise ValueError("invalid manifest row")
        digest, key = match.groups()
        name = PurePosixPath(key)
        if (
            name.is_absolute()
            or ".." in name.parts
            or str(name) != key
            or key in seen
            or key == "SHA256SUMS"
        ):
            raise ValueError("invalid or duplicate path")
        seen.add(key)
        path = root
        for part in name.parts:
            path = path / part
            if path.is_symlink():
                raise ValueError(f"unexpected link in {key}")
        if not path.is_file() or sha(path) != digest:
            raise ValueError(f"missing or changed {key}")
    return seen


def compared(root, original):
    record = json.loads((root / "reference/holdout-receipt.json").read_bytes())
    for filename in (
        "decision.json",
        "nominal.npz",
        "predictions.json",
        "regional-measures.csv",
        "scores.json",
    ):
        if sha(original / "holdout" / filename) != record["hashes"][filename]:
            raise ValueError(
                f"{filename} differs. Compare numerical values and environment before drawing conclusions."
            )
    if sha(original / "validation/per-region.csv") != sha(root / "reference/validation.csv"):
        raise ValueError("validation table differs")
    print("Validation scores and five test artifacts match byte for byte.")
    print("Contains modified Copernicus Sentinel data 2020.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compare", action="store_true", help="also expect an exact completed rebuild"
    )
    args = parser.parse_args()
    print(f"Matched {len(check())} files in the source manifest.")
    if args.compare:
        compared(HERE, HERE)
