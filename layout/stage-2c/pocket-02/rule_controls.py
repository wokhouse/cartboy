"""Replay the two inherited footprint exceptions on independent temporary copies."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def replay(src, root, omit):
    folder = root / omit
    folder.mkdir()
    for pattern in [
        "*.kicad_sch",
        "*.kicad_sym",
        "*.kicad_pro",
        "*.kicad_pcb",
        "*-lib-table",
        "*.pretty",
    ]:
        for file in src.glob(pattern):
            if file.is_dir():
                shutil.copytree(file, folder / file.name)
            else:
                shutil.copyfile(file, folder / file.name)
    rules = (src / "Pocket.kicad_dru").read_text().split("(rule ")
    assert len(rules) == 4
    remaining = [rule for rule in rules[1:] if not rule.startswith('"' + omit)]
    assert len(remaining) == 2
    (folder / "Pocket.kicad_dru").write_text(
        rules[0] + "".join("(rule " + r for r in remaining)
    )
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--severity-all",
            "--schematic-parity",
            "--all-track-errors",
            "-o",
            "drc.json",
            "Pocket.kicad_pcb",
        ],
        cwd=folder,
        check=True,
        capture_output=True,
    )
    d = json.loads((folder / "drc.json").read_text())
    issues = d["violations"]
    assert (
        not d["ignored_checks"]
        and not d["schematic_parity"]
        and len(d["unconnected_items"]) == 441
    )
    found = []
    for issue in issues:
        refs = [t["description"] for t in issue["items"]]
        assert issue["severity"] == "error"
        if omit == "HRO":
            assert (
                issue["type"] == "hole_clearance"
                and "0.2301 mm" in issue["description"]
                and "NPTH pad of J4" in refs
            ), issue
            assert all(" of J4" in ref for ref in refs)
        else:
            assert (
                issue["type"] == "clearance"
                and "0.1500 mm" in issue["description"]
                and all(" of U105 " in ref for ref in refs)
            ), issue
        found.append(
            sorted(int(m[1]) for item in refs if (m := re.match(r"Pad (\d+) ", item)))
        )
    expected = (
        [[1], [12]] if omit == "HRO" else [[i, i + 1] for i in [1, 2, 3, 4, 6, 7, 8, 9]]
    )
    assert sorted(found) == expected, (found, expected)
    print(
        "negative control:",
        omit,
        "rule absent, reproduced",
        len(found),
        "specific failures",
    )


if __name__ == "__main__":
    for rule in ("HRO", "DLH0010A"):
        replay(Path.cwd(), Path(sys.argv[1]), rule)
