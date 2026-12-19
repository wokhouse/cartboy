"""Check that the trial layout preserves all unrelated connections and labels."""

from collections import Counter

import pcbnew as pcb


def copper(board):
    tracks = board.Tracks()
    out = Counter()
    for i in range(tracks.size()):
        t = tracks[i]
        if t.GetClass() == "PCB_VIA":
            via = pcb.Cast_to_PCB_VIA(t)
            cross = (
                via.GetWidth(pcb.F_Cu),
                via.GetDrillValue(),
                via.TopLayer(),
                via.BottomLayer(),
            )
        else:
            cross = (t.GetWidth(), t.GetLayer())
        out[
            (
                t.GetNetname(),
                t.GetClass(),
                tuple(t.GetStart()),
                tuple(t.GetEnd()),
                cross,
            )
        ] += 1
    return out


def labels(b):
    ds = b.Drawings()
    return Counter(
        (
            t.GetText(),
            tuple(t.GetPosition()),
            t.GetTextAngleDegrees(),
            tuple(t.GetTextSize()),
            t.GetTextThickness(),
        )
        for t in (
            pcb.Cast_to_PCB_TEXT(ds[i])
            for i in range(ds.size())
            if ds[i].Type() == pcb.PCB_TEXT_T and ds[i].GetLayer() == pcb.F_SilkS
        )
    )


def compare(old, new):
    fp = {f.GetReference(): f for f in new.GetFootprints()}
    assert "SW2" not in fp, "mechanical contact still fitted"
    assert set(fp) == {f.GetReference() for f in old.GetFootprints()} - {"SW2"}
    old_lines = copper(old)
    delta = Counter({k: v for k, v in old_lines.items() if k[0] in ("/scan", "/free")})
    assert copper(new) == old_lines - delta
    for f in old.GetFootprints():
        r = f.GetReference()
        if r == "SW2":
            continue
        for q in f.Pads():
            n = q.GetNumber()
            if not n:
                continue
            pad = fp[r].FindPadByNumber(n)
            assert pad and tuple(pad.GetPosition()) == tuple(q.GetPosition())
            if (r, n) in {("U3", "4"), ("U3", "23"), ("RN4", "4")}:
                assert pad.GetNetname().startswith(
                    f"unconnected-({r}-"
                ) and pad.GetNetname().endswith(f"-Pad{n})")
            else:
                assert pad.GetNetname() == q.GetNetname(), (r, n)
    expect = Counter()
    for (name, *pos), count in labels(old).items():
        if name != "PORT":
            expect[("2a.2L" if name == "2a.1L" else name, *pos)] += count
    assert labels(new) == expect and expect.total() == 22
    print(
        "unchanged surviving tracks, vias, pad positions, service pads and label positions"
    )
