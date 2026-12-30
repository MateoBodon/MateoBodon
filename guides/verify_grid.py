"""Check the listed starts in the offline guide against both published grids.

Download the original and corrected tables linked in the guide, then run

    python3 verify_grid.py original.json corrected.json

Only Python 3.10+ and its standard library are needed. No network calls.
This checker reads the arrays behind “Listed starts” without running
JavaScript. The guide uses a separate calculation for “Every update”.
See PARTIAL_ORBIT.md for the coefficient paths. The recorded hashes
identify the exact input files. Codex wrote this checker.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

DIGESTS = (
    "9e9612c7c3fb0918271c556b0a20216bd621d52632d69c9f4b713c69c2e9d0de",
    "54410e233b3dba951667b5e7ba864e95b34344ee9beb9147fcedb54e959cf680",
)
BANDS = ("0.05", "0.01", "0.001", "0.0001")
STEPS = ("NOT_ATTAINED_BY_1000", 1, 2, 3, 5, 10, 20, 50, 99, 100, 200, 500, 1000)


def check(old_file: Path, new_file: Path, page: Path) -> tuple[int, int]:
    html = page.read_text(encoding="utf-8")
    arrays = re.findall(r"const S=(\[[0-9,]+\]),K=(\[[0-9,]+\]),", html)
    if len(arrays) != 1:
        raise ValueError("Expected one grid and its list of starts")
    data_text, starts_text = arrays[0]
    if json.loads(starts_text) != [0, *STEPS[1:]]:
        raise ValueError("The guide uses a different list of starts")
    packed = json.loads(data_text)
    if len(packed) != 32800:
        raise ValueError("Expected 32,800 comparisons")
    changed = [0, 0]
    for version, path in enumerate((old_file, new_file)):
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != DIGESTS[version]:
            raise ValueError(f"Wrong revision or modified data in {path.name}")
        data = json.loads(raw)
        seen = set()
        for group, cells in enumerate((data["cells"], data["source_sweep"]["cells"])):
            for row in cells:
                position = 81 if group else 9 * (row["i"] + 4) + row["j"] + 4
                base = 4 * (82 * (row["phi_index"] - 1) + position)
                for offset, tol in enumerate(BANDS):
                    slot = base + offset
                    code = packed[slot]
                    if type(code) is not int or not 0 <= code < 512 or slot in seen:
                        raise ValueError(f"Malformed or repeated entry {slot}")
                    seen.add(slot)
                    unstable, pair = divmod(code, 256)
                    old, new = divmod(pair, 16)
                    label = "UNSTABLE" if unstable else "STABLE"
                    if max(old, new) >= len(STEPS):
                        raise ValueError(f"Invalid code at position {slot}")
                    actual = STEPS[new if version else old]
                    if actual != row["persistent_entry"][tol] or row["asymptotic"] != label:
                        raise ValueError(f"Entry {slot} disagrees with {path.name}")
                    if version and old != new:
                        changed[group] += 1
        if seen != set(range(32800)):
            raise ValueError("Missing or unexpected positions")
    return tuple(changed)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 verify_grid.py original.json corrected.json")
    page_path = Path(__file__).with_name("convergence.html")
    grid, sweep = check(Path(sys.argv[1]), Path(sys.argv[2]), page_path)
    print("Checked all 32,800 pairs of listed results and their stability labels.")
    print(f"{grid:,} grid entries and {sweep:,} sweep entries changed.")
