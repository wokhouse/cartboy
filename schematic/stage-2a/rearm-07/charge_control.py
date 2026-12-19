"""Compare first permission, thermal veto, raw retry and clamp loss to 06."""

import sys
from pathlib import Path


def compare(r, charge, ntc):
    def sample(c):
        p = c.log[-1]
        return [p["feed"], p["ce_n"], p["cell_A"]]

    x = {}
    c = charge(r, 3.6, "weld", "weld")
    c.event("attached", request=False)
    c.event("grant", grant=True)
    c.event("active", grant=True, chg=True)
    x["before_weld_veto"] = sample(c)
    c.event("hot", grant=True, chg=True, ohms=ntc(45))
    x["weld_veto"] = sample(c)
    c.event("held", grant=True, chg=True)
    x["weld_held"] = sample(c)
    c = charge(r, 3.6, "ce", "ce")
    c.admit()
    x["before_ce_veto"] = sample(c)
    c.event("cold", grant=True, chg=True, ohms=ntc(10))
    x["ce_veto"] = sample(c)
    c.event("prepare", prime=True)
    c.event("clock", prime=True, grant=True)
    x["ce_retry"] = sample(c)
    c = charge(r, 3.6, "warm", "bias-open", adapter_ua=36.5)
    for t, e, g in [(36, 0, 0), (36, 1, 0), (36, 1, 1), (45, 1, 1)]:
        c.event("warm", prime=True, ohms=ntc(t), grant=bool(e), chg=bool(g))
    x["warm"] = sample(c)
    c = charge(r, 3.6, "healthy", "")
    c.admit()
    x["normal"] = sample(c)
    for label in ("normal", "before_ce_veto", "before_weld_veto"):
        assert x[label][0] > 2.7 and x[label][1] < 0.1 and x[label][2] < -0.4, label
    assert x["ce_veto"][2] > 0
    return x


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    if sys.argv[1:] == ["06"]:
        root = root.with_name("rearm-06")
    elif sys.argv[1:]:
        raise ValueError("only 06 or no argument")
    sys.path.insert(0, str(root))
    import charge

    assert __debug__ and Path(charge.__file__).resolve().parent == root
    x = compare(charge.Rig(), charge.Charge, charge.ntc)
    for k, v in x.items():
        print(k, *v)
    failed = [k for k in ("weld_veto", "weld_held", "ce_retry", "warm") if x[k][2] <= 0]
    if failed:
        raise SystemExit("negative cell current: " + ", ".join(failed))
