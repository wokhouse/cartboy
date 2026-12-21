"""Offline manufacturing screens. Current files are scratch *exports*, not order files."""

import csv
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal as D
from pathlib import Path

import shapely as sh
from dfm import measure
from films import read_plot
from shapely import LineString, Point, box

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "pocket-07"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(path, key):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    data = {a[key]: a for a in rows}
    need(len(data) == len(rows), str(path))
    return data


def get_parts(path):
    return table(path, "ref")


def identity(old, new):
    need(old == new, "part or new reference")
    need(
        len(new) == 135 and sum(p["fit"] == "fit" for p in new.values()) == 118,
        "population",
    )


def stock(records, parts):
    pooled = defaultdict(list)
    for r, p in parts.items():
        if p["fit"] == "fit":
            need(p["qty"] == "1" and p["code"] and p["mpn"], r)
            pooled[p["code"]].append(r)
    need(
        len(records) == len(pooled) == 54
        and {a["code"] for a in records} == set(pooled),
        "codes",
    )
    rows = []
    for a in records:
        c = a["code"]
        refs = pooled[c]
        m = a["mpn"]
        page = a["page_evidence"]["componentInfo"]
        search = a["search"]
        detail = a["detail"]
        need(
            sorted(a["refs"]) == sorted(refs)
            and all(parts[r]["mpn"] == m for r in refs),
            c,
        )
        for src in (search, detail, page):
            need((src["componentModelEn"], src["componentCode"]) == (m, c), c)
        need(
            a["tiers"]
            == page["prices"]
            == detail["prices"]
            == search["componentPrices"],
            c,
        )
        need(
            a["stock_search"] == search["stockCount"]
            and a["stock_detail"] == detail["stockCount"]
            and a["stock_page"] == page["overseasStockCount"],
            c,
        )
        avail = min(a["stock_page"], a["stock_search"], a["stock_detail"])
        need(
            avail == a["stock_floor"]
            and detail["componentStatus"] == "yes"
            and "Standard" in a["service"],
            c,
        )
        need(
            all(a["sources"][s]["http"] == 200 for s in ["page", "search", "detail"]), c
        )
        q = 5 * len(refs)
        minimum, loss, patch, buy = (
            int(detail[k])
            for k in ["leastNumber", "lossNumber", "leastPatchNumber", "minPurchaseNum"]
        )
        need(
            [minimum, loss, patch, buy]
            == [a["minimum"], a["loss"], a["leastPatchNumber"], a["minPurchaseNum"]],
            c,
        )
        quantities = [q, max(minimum, q + loss), max(minimum, patch, buy, q + loss)]

        def cost(n, tiers=a["tiers"], floor=avail, code=c):
            prices = [
                D(str(price))
                for lo, hi, price in tiers
                if lo <= n and (hi == -1 or n <= hi)
            ]
            need(len(prices) == 1 and prices[0] > 0 and n <= floor, code)
            return prices[0] * n

        rows.append(
            [
                c,
                m,
                " ".join(sorted(refs)),
                a["service"],
                a["process"],
                avail,
                *quantities,
                *map(cost, quantities),
                ";".join(a["issues"]),
            ]
        )
    return rows


def position_check(parts):
    current = table("positions.csv", "ref")
    old = table(SOURCE / "positions.csv", "ref")
    actual = table("included.csv", "Ref")
    need(current.keys() == old.keys() == parts.keys(), "inventory")
    need(
        {r for r in current if current[r] != old[r]} == {"R9", "R10", "C13", "C14"},
        "changed site",
    )
    need(
        set(actual) == {r for r, t in parts.items() if t["fit"] == "fit"},
        "placement list",
    )
    for r, a in actual.items():
        t = current[r]
        need(
            t["face"] == old[r]["face"]
            and a["Side"] == {"F": "top", "B": "bottom"}[t["face"]],
            r,
        )
        need(
            D(a["PosX"]) - 100 == D(t["x_mm"])
            and -D(a["PosY"]) - 35 == D(t["y_mm"])
            and D(a["Rot"]) == D(t["degrees"]),
            r,
        )
        need(
            a["Val"] == parts[r]["value"]
            and a["Package"] == parts[r]["footprint"].split(":")[-1],
            r,
        )
    return dict(Counter(a["Side"] for a in actual.values()))


def aperture(w, h):
    need(abs(w - 0.25) < 1e-6 and abs(h - 1.30) < 1e-6, "J2 aperture")


def stencil():
    # Parse physical flashes, not just the PAD margins in the board file.
    text = Path("films/Pocket-B_Paste.gbp").read_text()
    need("%FSLAX46Y46*%" in text and "%MOMM*%" in text, "Gerber units")
    rect = {
        int(k): (float(w), float(h))
        for k, w, h in re.findall(r"%ADD(\d+)R,([.\d]+)X([.\d]+)\*%", text)
    }
    inside = False
    current = -1
    seen = {}
    for row in text.splitlines():
        if row.startswith("%TO.C,"):
            inside = row == "%TO.C,J2*%"
        if row == "%TD*%":
            inside = False
        if m := re.fullmatch(r"D(\d+)\*", row):
            current = int(m[1])
        if inside and (m := re.fullmatch(r"X(\d+)Y-(\d+)D03\*", row)):
            point = tuple(round(int(m[i]) / 1e6 - o, 6) for i, o in [(1, 100), (2, 35)])
            need(point not in seen, "doubled J2")
            seen[point] = rect[current]
    for i in range(30):
        aperture(*seen.pop((24.5 - 0.5 * i, 16.735)))
    need(seen == {(8.1, 19.985): (1.8, 2.2), (26.4, 19.985): (1.8, 2.2)}, "J2 ears")
    for name, width in [("Cu", 0.3), ("Mask", 0.3), ("Paste", 0.25)]:
        land = read_plot(Path("svg") / ("Pocket-B_" + name + ".svg"))[2]
        for i in range(30):
            x = 24.5 - 0.5 * i
            (g,) = [a for a in land if a.centroid.distance(Point(x, 16.735)) < 1e-5]
            need(
                g.symmetric_difference(
                    box(x - width / 2, 16.085, x + width / 2, 17.385)
                ).area
                < 1e-6,
                "J2 " + name,
            )
    return {
        "contact_apertures": 30,
        "paste_width": 0.25,
        "copper_width": 0.30,
        "ears": 2,
    }


def referenced(plane, path, via=None):
    # Width as well as centre-line. Allow only the local signal hole/clearance.
    copper = path.buffer(0.09, quad_segs=40)
    if via is not None:
        copper = copper.difference(via.buffer(0.54, quad_segs=64))
    missing = copper.difference(plane).area
    need(missing < 1e-7, ("missing ground under trace, mm2", missing))


def usb(tracks):
    result = {}
    reference = Point(7.55 + 0.22, 13.44)
    for z, lay, signals in [
        (1, "In2", ["USB_N", "USB_P", "LINK_N", "LINK_P"]),
        (0, "In1", ["USB_DM", "USB_DP", "LINK_N", "LINK_P"]),
    ]:
        pos, neg, *_ = read_plot(Path("svg") / ("Pocket-" + lay + "_Cu.svg"))
        (g,) = [
            a
            for a in sh.get_parts(sh.union_all(pos).difference(sh.union_all(neg)))
            if a.covers(reference)
        ]
        for n in signals:
            paths = [
                LineString([p, q])
                for m, l, w, p, q in tracks
                if m == n and l == z and w == 0.18
            ]
            need(
                paths and len(paths) == sum(m == n and l == z for m, l, *_ in tracks), n
            )
            path = sh.union_all(paths)
            via = None
            if n.startswith("LINK"):
                (via,) = [Point(p) for m, l, w, p, q in tracks if m == n and l == 4]
                need(via.distance(path) < 1e-7, n)
            referenced(g, path, via)
            result[lay + "_" + n] = [
                round(path.length, 5),
                round(path.intersection(g).length, 5),
            ]
    need(
        any(n == "GND" and z == 4 and p == [7.55, 13.44] for n, z, w, p, q in tracks),
        "ground transfer",
    )
    return result


def contact(state):
    # Admissible idle histories with the existing U103.26 pull-up; not a floating-input model.
    return {"isolated": 1, "powered_idle": 1, "low": 0}[state]


def permission(samples):
    # Would this RX history alone uniquely prove game-off? Only three steady cases are tested.
    possible = {
        s
        for s in ["isolated", "powered_idle", "low"]
        if all(v == contact(s) for v in samples)
    }
    return possible == {"isolated"}


def holes(native):
    expected = []
    types = []

    def record(tag, d, a, b):
        return (tag, d, *sorted([tuple(round(x, 3) for x in p) for p in (a, b)]))

    for name, z, w, p, q in native["tracks"]:
        if z == 4:
            expected.append(record("PTH", 0.3, p, p))
            types.append("via")
    for t in native["sites"].values():
        for p, q, d in t["holes"]:
            expected.append(record("NPTH" if p == q else "PTH", d, p, q))
            types.append("part")
    hits = []
    for tag in ["PTH", "NPTH"]:
        data = Path("drills/Pocket-" + tag + ".drl").read_text()
        need("METRIC" in data, tag)
        tools = dict(re.findall(r"^(T\d+)C([.\d]+)$", data, re.MULTILINE))
        for row in data.splitlines():
            if row in tools:
                bit = float(tools[row])
            if row.startswith("X"):
                pts = [
                    (float(x) - 100, float(y) - 35)
                    for x, y in re.findall(r"X([.\d]+)Y-([.\d]+)", row)
                ]
                hits.append(record(tag, bit, pts[0], pts[-1]))
    need(Counter(expected) == Counter(hits), "drill file")
    gaps = {}
    for i, (_, d, a, b) in enumerate(expected):
        for j, (_, e, c, f) in enumerate(expected[:i]):
            pair = "_".join(sorted([types[i], types[j]]))
            gap = LineString([a, b]).distance(LineString([c, f])) - (d + e) / 2
            gaps[pair] = min(gaps.get(pair, 100), round(gap, 6))
    need(
        gaps["part_via"] >= 0.45
        and gaps["part_part"] >= 0.45
        and gaps["via_via"] >= 0.30,
        gaps,
    )
    return {"count": len(hits), "min_edge_mm": gaps}


def power():
    with open("pins.csv") as f:
        pins = {p["ref"] + "." + p["pin"]: p["net"] for p in csv.DictReader(f)}
    for n, keys in {
        "CTRL_RX": "U7.8 U103.26",
        "AUX_TX": "U7.5 U1.12",
        "SYS_3V3": "U7.3 U7.6",
        "SYS": "U105.1 U106.5 U106.6 U106.7 U106.8",
        "CE_GATE": "U103.21 Q101.1",
        "CE_N": "Q101.6 U105.4",
        "PACK": "J102.1 U105.2",
        "TS": "J102.2 U105.6",
        "GND": "J102.3",
    }.items():
        need(all(pins[k] == n for k in keys.split()), n)
    direct = 5 / (101 * 0.99) + 5 / (105.1 * 0.99)
    active = direct + 1 + 30 * 3.3 / (0.85 * 4.5) + 2
    stress = ((3.0145197 * 2.283727) + 3.3 * (0.59 + 0.03)) / (0.75 * 3.2) + 0.002
    return {
        "active_example_mA": round(active, 5),
        "suspend_remaining_after_dividers_and_bias_mA": round(2.5 - direct - 1, 5),
        "RX_high_20_proves_off": permission([1] * 20),
        "stress_A": round(stress, 5),
        "remaining_mOhm_after_connector": round(200 / stress - 40, 3),
    }


def main():
    data = json.loads(Path("native.json").read_text())
    parts = get_parts("parts.csv")
    identity(get_parts(SOURCE / "parts.csv"), parts)
    rows = stock(
        [
            json.loads(t)
            for t in (HERE / "evidence/01-parts.jsonl").read_text().splitlines()
        ],
        parts,
    )
    with open("supply.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "code",
                "part",
                "refs",
                "service",
                "process",
                "stock_floor",
                "qty_fitted",
                "qty_loss",
                "qty_minima",
                "cost_fitted",
                "cost_loss",
                "cost_minima",
                "issues",
            ]
        )
        w.writerows(rows)
    totals = [str(sum(r[i] for r in rows)) for i in range(6, 12)]
    stats = {
        "DFM": measure(data),
        "positions": position_check(parts),
        "catalog_rows": len(rows),
        "lot_5_qty_then_cost": totals,
        "J2": stencil(),
        "holes": holes(data),
        "usb_mm_total_and_over_ground": usb(data["tracks"]),
        "screen": power(),
        "order": "HOLD",
    }
    Path("preflight.json").write_text(
        json.dumps(stats, indent=2, sort_keys=True) + "\n"
    )
    print(stats)


if __name__ == "__main__":
    main()
