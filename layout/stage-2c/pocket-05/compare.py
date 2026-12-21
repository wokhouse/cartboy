"""Study displacements, projected contact pairs and slot crossings, not routes."""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from shapely import LineString

from flex import checkslot


def read(name):
    return json.loads(Path(name).read_text())


def rows(name):
    return list(csv.DictReader(Path(name).read_text().splitlines()))


def save(name, data):
    with Path(name).open("w") as f:
        w = csv.DictWriter(f, fieldnames=data[0], lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def rnd(n):
    return round(n, 5)


def calc():
    raw = read("readback.json")
    slot = checkslot(raw)
    new = raw["sites"]
    old = read("../pocket-04/readback.json")["sites"]

    def item(r):
        a, b = old[r], new[r]
        x, y = a["xy"]
        u, v = b["xy"]
        return {
            "ref": r,
            "group": b["group"],
            "face": a["face"] + ">" + b["face"],
            "old_x": x,
            "old_y": y,
            "new_x": u,
            "new_y": v,
            "old_deg": a["deg"] % 360,
            "new_deg": b["deg"] % 360,
            "move_mm": rnd(math.dist(a["xy"], b["xy"])),
            "turn_deg": (b["deg"] - a["deg"]) % 360,
        }

    moves = [item(r) for r in sorted(old)]
    save("moves.csv", moves)

    def coords(source, key):
        ref, pin = key.split(".")
        (p,) = [p for p in source[ref]["pads"] if p["pin"] == pin]
        return p["net"], p["pos"]

    def delta(label, a, b):
        n, p = coords(new, a)
        m, q = coords(new, b)
        assert m == n
        d = math.dist(p, q)
        before = math.dist(coords(old, a)[1], coords(old, b)[1])
        assert coords(old, a)[0] == coords(old, b)[0] == n
        return {
            "role": label,
            "from": a,
            "to": b,
            "net": n,
            "old_mm": rnd(before),
            "new_mm": rnd(d),
            "delta_mm": rnd(d - before),
            "slot_in_projection": LineString([p, q]).intersects(slot),
        }

    links = [
        delta(*seq.split())
        for seq in [
            "game J102.1 U2.10",
            "game_ground J102.3 U2.2",
            "game_input J102.1 C18.1",
            "game_return J102.3 C18.2",
            "bank_return J102.3 C19.2",
            "pack_to_charger J102.1 U105.2",
            "charger_ground J102.3 U105.5",
            "usb J4.2 U105.10",
            "usb_other J4.11 U105.10",
            "ctrl U105.1 U106.5",
            "cart_input J102.1 C101.1",
            "cart_input_return J102.3 C101.2",
            "cart J102.1 U101.6",
            "cart_ground J102.3 U101.4",
            "cart_out C102.1 P101.1",
            "cart_return C102.2 P102.1",
            "cart_inductor L101.2 P101.1",
            "cart_return_to_chip P102.1 U101.4",
            "local_return C102.2 U101.4",
            "pressure U104.2 U103.20",
            "pressure_bias U104.2 RN109.4",
            "enable R5.1 U2.12",
            "ilim R111.1 U105.7",
            "iset R112.1 U105.8",
            "sense R13.2 U5.3",
            "bias_return U2.2 C20.2",
            "clamp_n D1.6 U4.6",
            "clamp_p D1.4 U4.7",
        ]
    ]
    save("links.csv", links)
    nets = defaultdict(list)
    for r, t in new.items():
        for pad in t["pads"]:
            if pad["pin"]:
                nets[pad["net"]].append((r, pad["pos"]))
    spans = []

    def table(path):
        values = rows(path + "spans.csv")
        v = {p["net"]: p for p in values}
        assert len(values) == len(v) == 106
        return v

    baseline = table("../pocket-04/")
    now = table("")
    assert now.keys() == baseline.keys()
    for n, row in now.items():
        a = baseline[n]
        assert row["contacts"] == a["contacts"] and row["opens"] == a["opens"]
        d = float(row["chord_mm"])
        before = float(a["chord_mm"])
        both = any(y < 36.85 for _, (_, y) in nets[n]) and any(
            y > 38.65 for _, (_, y) in nets[n]
        )
        spans.append(
            {
                "net": n,
                "old_mm": before,
                "new_mm": d,
                "delta_mm": rnd(d - before),
                "before": a["pin_a"] + " " + a["pin_b"],
                "after": row["pin_a"] + " " + row["pin_b"],
                "both_banks": both,
            }
        )
    save("changes.csv", spans)

    def group(r):
        return "longer" if r > 0 else "shorter" if r < 0 else "same"

    s = read("stack.json")
    prev = read("../pocket-04/stack.json")["b"]
    w = read("windows.json")
    w0 = read("../pocket-04/windows.json")["b"]

    def sums(t):
        return {
            n: rnd(sum(t[i][n] for i in ["out", "return"])) for n in ("span", "surface")
        }

    result = {
        "changed": sum(a != new[k] for k, a in old.items()),
        "translated": sum(bool(x["move_mm"]) for x in moves),
        "face_swaps": [x["ref"] for x in moves if x["face"][0] != x["face"][-1]],
        "pairs": Counter(group(float(j["change_mm"])) for j in rows("pairs.csv")),
        "nets": Counter(group(j["delta_mm"]) for j in spans),
        "both_banks": sum(j["both_banks"] for j in spans),
        "case_height": read("fold.json")["case_height"],
        "old_cart": sums(w0),
        "cart": sums(w),
        "old_wire": sum(prev["wires"]["lengths"]),
        "flat_wire": s["wire_total"],
        "wire": s["shorter"]["total"],
        "more_wire": rnd(s["shorter"]["total"] - sum(prev["wires"]["lengths"])),
        # Conductivity is a sensitivity check only. Separate surface and harness terms.
        "extra_wire_mOhm": rnd(
            (s["shorter"]["total"] - sum(prev["wires"]["lengths"])) * 0.01724 / 0.326
        ),
        "outer_band": [
            x["ref"] for x in rows("setbacks.csv") if float(x["outer_mm"]) < 2.5
        ],
        "slot_band": [
            x["ref"] for x in rows("setbacks.csv") if float(x["slot_mm"]) < 2.5
        ],
    }
    print(result)
    Path("delta.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    calc()
