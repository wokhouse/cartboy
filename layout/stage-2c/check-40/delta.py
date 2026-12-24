"""Full native comparison: retain the product, including graphic strokes and keepouts."""

from collections import Counter
from pathlib import Path

from kicad_mcp import sexpr as s

G = s.get_first


def inventory(d, rev):
    b = s.load_file_checked(Path(d) / "Pocket.kicad_pcb")
    title = G(b, "title_block")
    tag = G(title, "rev")
    assert tag[1] == "2c." + rev
    tag[1] = "REV"
    fixed = Counter()
    text = []
    cap = []
    service = []
    for x in b:
        if isinstance(x, list):
            if x[0] in ("segment", "via"):
                continue
            if x[0] == "zone":
                x = [
                    a for a in x if not isinstance(a, list) or a[0] != "filled_polygon"
                ]
            if x[0] == "footprint" and G(x, "property")[2] == "C113":
                cap.append((G(x, "uuid")[1], x[1]))
                continue
            if x[0] == "gr_text" and (
                x[1] in ["C113", "UPDI", rev + "R"]
                or (x[1] == "G" and G(x, "at")[1] == "100.8")
            ):
                text.append((x[1], G(x, "layer")[1]))
                continue
            if x[0] == "gr_circle" and G(x, "layer")[1] == "F.Mask":
                service.append((G(x, "center")[1:], G(x, "end")[1:]))
                continue
        fixed[str(x)] += 1
    assert len(cap) == 1 and cap[0][1] == "Trial65:C_0805"
    assert service == (
        [] if rev == "39" else [(["101.86", "72.65"], ["102.41", "72.65"])]
    )
    allowed = [(rev + "R", "F.SilkS"), ("UPDI", "F.SilkS")]
    allowed += (
        [("C113", "B.SilkS")]
        if rev == "39"
        else [("G", "F.SilkS"), ("C113", "F.SilkS")]
    )
    assert sorted(text) == sorted(allowed)
    return fixed, cap


assert __debug__ and inventory("../base", "39") == inventory(".", "40")
print(
    "Only route records, fill, C113, fixture opening, service labels and revision can differ."
)
