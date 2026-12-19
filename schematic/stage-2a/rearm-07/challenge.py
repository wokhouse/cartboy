"""Matched outlet challenges. Run separately in each revision, never swap pin maps."""

import json
import sys


def replay(r):
    def show(a):
        return [a["pair"], a["starts"], a["tip"]]

    results = {"draw": show(r.start())}
    results["false_rest_live"] = show(r.event(1, 1, fault="idle-high"))
    r.start()
    results["expiry"] = show(r.event(1, 1, expire=True, brief=True))
    results["false_rest_expired"] = show(r.event(1, 1, fault="idle-high", carry=True))
    r.reset()
    r.event(0, 0)
    r.event(1, 0)
    results["withheld"] = show(r.event(1, 1, fault="token-low", brief=True))
    results["first_late"] = show(r.event(1, 1, carry=True))
    for fault in ("wire", "blink", "en-low"):
        r.start()
        results[fault] = show(r.event(1, 1, fault=fault, brief=fault != "wire"))
        results["return_" + fault] = show(r.event(1, 1))
    results["fresh"] = show(r.fresh())
    return results


def failures(report):
    assert report["draw"][:2] == ["11", 1] and report["draw"][2] > 2
    assert report["fresh"][:2] == ["11", 2] and report["fresh"][2] > 2
    assert report["withheld"][1] == 0 and report["withheld"][2] < 0.001
    assert report["expiry"][1] == 1 and report["expiry"][2] < 0.001
    for key in ("wire", "blink", "en-low"):
        assert report[key][1] == 1 and report[key][2] < 0.001, key
    errors = []
    if report["false_rest_live"][1] != 1:
        errors.append("extension")
    for k in (
        "false_rest_expired",
        "first_late",
        "return_wire",
        "return_blink",
        "return_en-low",
    ):
        _, starts, volts = report[k]
        if volts >= 0.001 or starts != int(k != "first_late"):
            errors.append(k)
    return errors


if __name__ == "__main__":
    from pathlib import Path

    root = Path(__file__).resolve().parent
    if sys.argv[1:] == ["05b"]:
        root = root.with_name("rearm-05")
    elif sys.argv[1:]:
        raise ValueError("only 05b or no arguments")
    sys.path.insert(0, str(root))
    import analog

    assert __debug__ and Path(analog.__file__).resolve().parent == root
    data = replay(analog.Rig())
    print(json.dumps(data, indent=2))
    bad = failures(data)
    if bad:
        raise SystemExit("failed: " + ", ".join(bad))
