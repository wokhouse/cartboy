"""Compare reopened layer outputs and native records to 2c.38."""

import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "check-38"))
from air import split_ring, ring
from verify_ink import Face, gerber, stroke, union_all, sh
from PIL import Image, ImageChops


def title(d):
    f = Face(d, "F")
    pens = gerber(d, "F")
    ink = union_all([stroke((x, y), (u, v), w) for x, y, u, v, w in pens])
    # Old stamp occupied this bottom window. The ring ends above it.
    assert not ink.intersects(sh.box(12.5, 54.92, 22, 56.5)), "footer ink remains"
    logo = union_all(
        [stroke((x, y), (u, v), w) for x, y, u, v, w in pens if w == 0.315]
    )
    letters = sorted(sh.get_parts(logo), key=lambda g: g.bounds[0])
    assert len(letters) == 7
    assert min(g.bounds[3] - g.bounds[1] for g in letters) > 1.6
    assert min(g.distance(h) for g, h in zip(letters, letters[1:])) > 0.30
    (version,) = [g for n, g in f.words if n == "39R"]
    assert len(sh.get_parts(version)) == 3
    x1, y1, x2, y2 = logo.bounds
    left, top, right, bottom = version.bounds
    assert (
        0.15 < left - x2 < 0.6
        and 0.3 <= top < y1
        and y2 - bottom > 0.5
        and bottom - top > 1
    )
    assert f.gap(version)["edge"] >= 0.3
    return dict(
        wordmark_bounds_mm=[round(i, 5) for i in logo.bounds],
        revision_bounds_mm=[round(i, 5) for i in version.bounds],
        revision_lift_mm=round(y2 - bottom, 5),
        horizontal_gap_mm=round(left - x2, 5),
    )


def plot(p):
    text = p.read_text().splitlines()
    # Keep all actual draw commands. Drop only creation time and the project revision token.
    return [
        row.replace(",2c.39*%", ",2c.38*%") if row.startswith("%TF.ProjectId,") else row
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

    mtitle = title(b)

    def text(scene, stamp):
        return sorted(t for t in scene["txt"] if t[2] != stamp)

    assert (
        text(one, "CARTBOY  38R") == text(two, "39R") and len(text(two, "39R")) == 190
    )
    assert one["circles"] == two["circles"]
    # Check the rendered front outside the logo and former footer windows too.
    diff = ImageChops.difference(
        Image.open(a / "F.png").convert("RGB"), Image.open(b / "F.png").convert("RGB")
    )
    assert diff.size == (1656, 2712)
    for window in [(480, 0, 1280, 105), (608, 2636, 1052, 2712)]:
        assert diff.crop(window).getbbox()
        diff.paste((0, 0, 0), window)
    assert diff.getbbox() is None, diff.getbbox()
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
        title=mtitle,
        unchanged_sites=162,
        changed_plot="F.Silkscreen",
        unchanged_plots=len(files) - 1,
    )
    print(data)
    (b / "delta.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__
    compare(Path(sys.argv[2]), Path(sys.argv[3]))
