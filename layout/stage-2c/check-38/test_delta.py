"""Compare reopened layer outputs and native records to 2c.37."""

import sys, json
from pathlib import Path
from air import split_ring, ring
from verify_ink import Face


def plot(p):
    text = p.read_text().splitlines()
    # Keep all actual draw commands. Drop only creation time and the project revision token.
    return [
        row.replace(",2c.38*%", ",2c.37*%") if row.startswith("%TF.ProjectId,") else row
        for row in text
        if not row.startswith(
            (
                "%TF.CreationDate,",
                "G04 Created by KiCad (PCBNEW ",
                "; DRILL file KiCad ",
                "; #@! TF.CreationDate,",
            )
        )
    ]


def compare(a, b):
    for file in (
        "readback.json",
        "routes.json",
        "saved-pads.json",
        "included.csv",
        "key.csv",
        "B.png",
    ):
        assert (a / file).read_bytes() == (b / file).read_bytes(), file
    one, two = [json.loads((d / "scene.json").read_text()) for d in (a, b)]
    assert one["parts"] == two["parts"] and len(two["parts"]) == 162

    def text(t, rev):
        return sorted(item for item in t["txt"] if item[2] != "CARTBOY  " + rev + "R")

    assert text(one, "37") == text(two, "38") and len(text(two, "38")) == 190
    assert all(
        len(json.loads((b / r).read_text())["ignored_checks"]) == 0
        for r in ("erc.json", "drc.json", "refill.json")
    )
    for report in ["drc.json", "refill.json"]:
        obj = json.loads((b / report).read_text())
        assert all(
            not obj[key]
            for key in ["violations", "unconnected_items", "schematic_parity"]
        )
    assert not any(
        s["violations"] for s in json.loads((b / "erc.json").read_text())["sheets"]
    )

    def inventory(d):
        return {
            p.relative_to(d)
            for f in ("films", "drills")
            for p in (d / f).iterdir()
            if p.suffix != ".gbrjob"
        }

    files = inventory(a)
    assert files == inventory(b) and len(files) == 15
    different = {p.suffix for p in files if plot(a / p) != plot(b / p)}
    assert different == {".gto"}, different

    front = (b / "films/Pocket-F_Silkscreen.gto").read_text()
    # A missing half or a shifted endpoint must not survive the arc reader.
    for broken in [
        front.replace("G02*", "G01*", 1),
        front.replace("I1955000J0", "I1955001J0", 1),
    ]:
        try:
            split_ring(broken, b)
        except AssertionError:
            continue
        raise AssertionError("accepted broken circle")
    _, m = ring(Face(b, "F"))
    data = dict(
        front_guide=m,
        removed_crosses=7,
        removed_rays=9,
        unchanged_sites=162,
        changed_plot="F.Silkscreen",
        unchanged_plots=len(files) - 1,
    )
    print(data)
    (b / "delta.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__
    compare(Path(sys.argv[2]), Path(sys.argv[3]))
