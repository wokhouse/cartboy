"""Verify the legend-only review copy against the original, without opening either in KiCad."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUTE = HERE.with_name("route-01")
PCB = "Minimum.kicad_pcb"
# Match complete top-level gr_text entries on this one revision only. No footprint text.
FRONT = re.compile(
    rb'\n\t\(gr_text "([^"\n]*)"\n\t\t\(at [^\n]*\n\t\t\(layer "F.SilkS"\).*?\n\t\)',
    re.DOTALL,
)


def run(d, *args):
    subprocess.run(args, cwd=d, check=True, stdout=subprocess.DEVNULL)


def main():
    if not __debug__:
        sys.exit("Enable assertions.")
    assert (
        hashlib.sha256((ROUTE / "SHA256SUMS").read_bytes()).hexdigest()
        == "2c43e72b05acc3af76b877a7ebaf43aa4e9a6c04453c95e48abc81060f72243a"
    )
    for d in (ROUTE, HERE):
        run(d, "sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS")
    original, preview = [(d / PCB).read_bytes() for d in (ROUTE, HERE)]
    assert len(FRONT.findall(original)) == 7
    assert len(FRONT.findall(preview)) == 23
    assert {x.decode() for x in FRONT.findall(preview)} == {
        "OUT+",
        "OUT-",
        "PACK",
        "USB-C",
        "LEVEL",
        "LOGIC",
        "CHG",
        "PORT",
        "AIR",
        "MCU",
        "BUCK",
        "SEL",
        "RGB",
        "GND",
        "3V3",
        "DIO",
        "CLK",
        "RST",
        "TX",
        "RX",
        "2a.1L",
        "NO BUILD",
        "NO POWER",
    }
    assert FRONT.sub(b"", preview) == FRONT.sub(b"", original)
    assert not (HERE / "Minimum.kicad_dru").exists()
    print(
        "only 23 front text objects replace the 7 original ones; all other board bytes match"
    )
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("TMPDIR", Path.home() / ".cache")
    ) as root:
        d = Path(root)
        for name in [
            "Minimum.kicad_sch",
            "Minimum.kicad_pro",
            "fp-lib-table",
            "sym-lib-table",
            "Base45.kicad_sym",
            "Shapes",
            "Base45.pretty",
        ]:
            f = HERE / name
            if f.is_file():
                assert f.read_bytes() == (ROUTE / name).read_bytes()
                shutil.copyfile(f, d / name)
            else:

                def tree(q):
                    return {v.name: v.read_bytes() for v in q.iterdir()}

                assert tree(f) == tree(ROUTE / name)
                shutil.copytree(f, d / name)
        shutil.copyfile(HERE / PCB, d / PCB)
        cfg = json.loads((d / "Minimum.kicad_pro").read_bytes())
        for phase, options in enumerate(
            [[], [], ["--refill-zones", "--save-board"], []]
        ):
            run(
                d,
                "kicad-cli",
                "sch",
                "erc",
                "--severity-all",
                "--format",
                "json",
                "--exit-code-violations",
                "-o",
                "erc.json",
                "Minimum.kicad_sch",
            )
            run(
                d,
                "kicad-cli",
                "pcb",
                "drc",
                "--severity-all",
                "--all-track-errors",
                "--schematic-parity",
                "--format",
                "json",
                "--exit-code-violations",
                *options,
                "-o",
                "drc.json",
                PCB,
            )
            erc, drc = [
                json.loads((d / f).read_bytes()) for f in ("erc.json", "drc.json")
            ]
            assert not any(s["violations"] for s in erc["sheets"])
            assert not any(
                drc[k] for k in ["violations", "schematic_parity", "unconnected_items"]
            )
            if phase == 0:
                for c, report in [
                    (cfg["board"]["design_settings"], drc),
                    (cfg.setdefault("erc", {}), erc),
                ]:
                    c.setdefault("rule_severities", {}).update(
                        {r["key"]: "warning" for r in report["ignored_checks"]}
                    )
                (d / "Minimum.kicad_pro").write_text(json.dumps(cfg))
            else:
                assert not erc["ignored_checks"] and not drc["ignored_checks"]
        print(
            "saved, expanded, refilled and reopened: 0 ERC, DRC, opens or schematic differences"
        )
    for d in (ROUTE, HERE):
        run(d, "sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS")
    print("review only. route-01 safety failures still apply. do not build or power.")


if __name__ == "__main__":
    main()
