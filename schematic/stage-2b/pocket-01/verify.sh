#!/usr/bin/env bash
# Run in scratch. Do not generate a board or use a programming interface.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
out=$(mktemp -d "${TMPDIR:-$HOME/.cache}/pocket-replay.XXXXXXXX")
trap 'rm -rf -- "$out"' EXIT
cp -R Pocket.kicad_{pro,sym,sch} {Keys,Media,Rails}.kicad_sch Pocket.pretty {fp,sym}-lib-table "$out/"
(
    cd "$out"
    kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
    kicad-cli sch export netlist --format kicadxml -o actual.xml Pocket.kicad_sch
    fields=Reference,Value,Footprint,MPN,CandidateCode,QUANTITY,DNP
    kicad-cli sch export bom --fields "$fields" --labels "$fields" -o assembly.csv Pocket.kicad_sch
    kicad-cli sch export pdf --exclude-pdf-metadata -o check.pdf Pocket.kicad_sch
    python3 -B "$here/check.py" actual.xml assembly.csv
    uv run --offline --no-project --with pymupdf python -B -c '
import sys,json,pymupdf as p
from pathlib import Path
erc=json.loads(Path("erc.json").read_text())
assert not erc["ignored_checks"]
assert len(erc["sheets"])==4 and not any(s["violations"] for s in erc["sheets"])
with p.open(sys.argv[1]) as ref,p.open("check.pdf") as trial:
    assert len(ref)==len(trial)==4
    for d in [ref,trial]:
        assert {a["page"] for a in d[0].get_links() if a["kind"]==p.LINK_GOTO}=={1,2,3}
        assert "4227" in d[2].get_text() and "3787" in d[2].get_text()
    for a,b in zip(ref,trial,strict=True):
        assert a.rect==b.rect and a.get_text()==b.get_text()
        assert a.get_pixmap().samples==b.get_pixmap().samples
print("Four sheets: ERC clean, no disabled checks. All sheet links and rendered pages match.")' "$here/Pocket.pdf"
)
/usr/bin/python3 -B -m unittest -v test_schematic
sha256sum --strict --quiet -c SHA256SUMS
