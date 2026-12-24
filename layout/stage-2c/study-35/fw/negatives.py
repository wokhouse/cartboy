"""The paired controller tests must detect each single rollback."""

import shutil
import subprocess
import sys
from pathlib import Path

zig = sys.argv[1]
for case, file, old, new, data in [
    ("refuse_room", "guard.h", "s.fraction>229", "s.fraction>203", "basic"),
    (
        "remove_readback",
        "guard.h",
        " && s.pin>=s.ts-55 && s.pin<=s.ts+55",
        "",
        "faults",
    ),
    ("skip_final", "guard.h", "&&s.arm&&test_window(s);", "&&s.arm;", "faults"),
    (
        "client_blind",
        "resident.h",
        "if(t>249&&!plausible(s))",
        "if(t>249&&s.bus==0)",
        "faults",
    ),
]:
    d = Path(case)
    d.mkdir()
    for n in ("test_start.c", "guard.h", "resident.h"):
        shutil.copyfile(Path("fw") / n, d / n)
    p = d / file
    s = p.read_text()
    assert s.count(old) == 1
    if case == "client_blind":
        s = s.replace("if(!plausible(s))goto stop;", "if(s.bus==0)goto stop;")
    p.write_text(s.replace(old, new))
    exe = d / "test"
    subprocess.run(
        [
            zig,
            "cc",
            "-std=c11",
            "-O2",
            "-UNDEBUG",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-DRATIO_REVIEW",
            d / "test_start.c",
            "-o",
            exe,
        ],
        check=True,
    )
    with open(data + ".txt") as f:
        r = subprocess.run([exe], stdin=f, capture_output=True, text=True, check=False)
    if case == "client_blind":
        assert r.returncode == -6 and "!z.ce" in r.stderr, r
    else:
        assert r.returncode == 1 and "mismatches=" in r.stdout, r
    print(case, "detected")
