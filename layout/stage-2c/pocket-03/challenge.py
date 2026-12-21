"""Deliberately break access on disposable copies of the extracted geometry."""

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def disturb(original, feature):
    d = copy.deepcopy(original)
    variants = {
        "boot": ("Rear-study", "Circle", [30.95, 11.05]),
        "flex": ("Rear-study", "Rect", [8.55, -1.8]),
        "speaker": ("Rear-study", "Rect", [2.25, 35.65]),
    }
    for guide in d["guides"]:
        if guide[:3] == list(variants[feature]):
            guide[2][0] += 0.5
            return d
    raise AssertionError(feature)


if __name__ == "__main__":
    source = Path.cwd()
    original = json.loads(Path("readback.json").read_text())
    with tempfile.TemporaryDirectory(dir=source) as tmp:
        # Preserve measure.py's ../pocket-02 reference without publishing any generated files.
        check = Path(tmp) / "review"
        check.mkdir()
        (Path(tmp) / "pocket-02").symlink_to(
            (source / "../pocket-02").resolve(), target_is_directory=True
        )
        for name in ["models.csv", "drc.json", "pins.csv"]:
            (check / name).symlink_to(source / name)
        for feature in ("control", "boot", "flex", "speaker"):
            data = original if feature == "control" else disturb(original, feature)
            (check / "readback.json").write_text(json.dumps(data))
            proc = subprocess.run(
                [sys.executable, "-B", str(source / "measure.py")],
                cwd=check,
                capture_output=True,
                check=False,
                text=True,
            )
            if feature == "control":
                assert proc.returncode == 0, proc.stderr
            else:
                assert (
                    proc.returncode != 0
                    and "AssertionError" in proc.stderr
                    and "in " + ("disk" if feature == "boot" else "rect") in proc.stderr
                ), proc.stderr
        print("guide controls: original accepted, 3 independent displacements rejected")
