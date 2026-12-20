#!/usr/bin/env bash
# No device, network, regeneration in place, or order output.
set -euo pipefail
unset INVENTORY PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
(cd ../../.. && sha256sum --strict --quiet -c bom/stage-2a/feature-13/inputs.sha256)
python3 -B -m unittest discover -v
python3 -B report.py
python3 -B -c '
from test_features import Features,unittest,os
for prev in ("core-12", "lean-11"):
    os.environ["INVENTORY"]="../"+prev+"/parts.csv"
    result=unittest.TestResult()
    unittest.TestLoader().loadTestsFromTestCase(Features).run(result)
    assert any(t._testMethodName=="test_preheat_and_draw" for t,_ in result.failures)
    print("Rejected predecessor for preheat:",prev)'
(cd ../../../firmware/stage-2a/feature-13 && bash verify.sh)
sha256sum --strict --quiet -c SHA256SUMS
