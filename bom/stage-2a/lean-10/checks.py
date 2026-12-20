"""Read-only desk screens. DC and edge results are not timing or hardware evidence."""

from __future__ import annotations

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name("lean-09")
ROOT = HERE.parents[2]
CAD = ROOT / "schematic/stage-2a/lean-10"
sys.path.insert(0, str(OLD))
try:
    import design
    import host as h
    import limits
    import replay
finally:
    sys.path.pop(0)
for module in (design, h, limits, replay):
    if Path(module.__file__).resolve().parent != OLD:
        raise ImportError(module.__file__)
read = design.budget.read
index = design.budget.index


def validate(rows):
    """Allow only the reviewed electrical changes relative to the verified selector."""
    old = design.candidate("select")
    design.check(old, "select")
    parts = index(rows)
    if old.keys() - parts.keys() != {
        "C8",
        "C3",
        "R9",
        "R10",
    } or parts.keys() - old.keys() != {"RN11"}:
        raise ValueError("wrong cut list")
    for k in parts.keys() & old.keys():
        changed = {j for j in old[k] if parts[k][j] != old[k][j]}
        allowed = {
            "C2": {"code", "mpn", "maker", "package", "rating", "purpose"},
            "U7": {"purpose"},
        }
        if changed - allowed.get(k, set()):
            raise ValueError(k)
    for ref, mpn, code, rating, nets in [
        (
            "RN11",
            "YC164-FR-075K1L",
            "C711414",
            "4 × 5.1 kΩ ±1% isolated",
            "cc1 0 0 cc2 0 0 0 0",
        ),
        ("C2", "CL32B226KAJNNNE", "C309062", "22 µF 25 V X7R ±10%", "out 0"),
    ]:
        r = parts[ref]
        if (r["mpn"], r["code"], r["rating"], r["pins_by_number"]) != (
            mpn,
            code,
            rating,
            nets,
        ):
            raise ValueError(ref)
    return parts


def terminal_map(parts):
    result = {(ref, "1"): net for ref, net in design.contract.bare.items()}
    for ref, r in parts.items():
        for n, net in enumerate(r["pins_by_number"].split()):
            result[ref, "ABCD"[n] if ref == "SW1" else str(n + 1)] = net
    return result


def decode(path):
    doc = ET.parse(path / "pins.xml")
    nodes = {}
    for net in doc.findall("./nets/net"):
        for node in net.findall("node"):
            key = node.get("ref"), node.get("pin")
            if key in nodes:
                raise ValueError(key)
            nodes[key] = net.get("name")
    return doc, nodes


def compare_pins(parts, nodes):
    expected = terminal_map(parts)
    if nodes.keys() != expected.keys():
        raise ValueError("terminal inventory")
    multiplicity = Counter(expected.values())
    for key, signal in expected.items():
        got = nodes[key]
        if multiplicity[signal] == 1:
            if not (
                (signal == "pg" or signal.startswith("nc"))
                and got.startswith("unconnected-(" + key[0] + "-")
                and got.endswith("-Pad" + key[1] + ")")
            ):
                raise ValueError(key)
        elif got != "/" + signal:
            raise ValueError((key, signal, got))
    if len(set(nodes.values())) != len(multiplicity):
        raise ValueError("net merge")


def drawing(path, parts):
    doc, nodes = decode(path)
    compare_pins(parts, nodes)
    for point, bad in [
        (("P2", "1"), "/0"),
        (("RN11", "4"), "/cc1"),
        (("U3", "2"), "/spent_n"),
        (("U1", "3"), "/0"),
        (("U7", "3"), "/want"),
        (("TP05", "1"), "/0"),
    ]:
        try:
            compare_pins(parts, {**nodes, point: bad})
        except ValueError:
            continue
        raise AssertionError(point)
    comps = doc.findall("./components/comp")
    assert len(comps) == len(parts) + len(design.contract.bare)
    assert {r.get("ref") for r in comps} == parts.keys() | design.contract.bare.keys()
    fitted = read(path / "fitted.csv")
    assert (
        len(fitted) == len(parts) and {r["Reference"] for r in fitted} == parts.keys()
    )
    for row in fitted:
        key = row["Reference"]
        r = parts[key]
        assert (
            row["MPN"] == r["mpn"]
            and row["CandidateCode"] == r["code"]
            and row["ModelRef"] == key
        )
        assert (
            row["QUANTITY"] == "1"
            and not row["DNP"]
            and row["Status"] == "10  |  REVIEW ONLY"
        )
        assert row["Footprint"] and row["Value"]
    for ref, val, fp in [
        ("C2", "22µF", "Capacitor_SMD:C_1210_3225Metric"),
        ("RN11", "4x5.1k", "Resistor_SMD:R_Array_Convex_4x0603"),
        ("R1", "6.65kΩ", "Trial65:R_0603"),
    ]:
        item = next(r for r in fitted if r["Reference"] == ref)
        assert item["Value"] == val and item["Footprint"] == fp
    erc = json.loads((path / "erc.json").read_text())
    assert not erc["ignored_checks"] and set(erc["included_severities"]) == {
        "error",
        "warning",
        "exclusion",
    }
    assert erc["sheets"] and all(not s["violations"] for s in erc["sheets"])
    print(
        f"KiCad: {len(fitted)} fitted; {len(comps) - len(fitted)} bare; {len(nodes)} pins; {len(set(nodes.values()))} nets incl. NC; 6 injected mistakes rejected; no ERC findings"
    )


def behavior(rows):
    # validate() first asserts byte-equivalent inputs on every active device and every
    # feedback/stop/sense resistor. The three changed networks are outside the DC model.
    parts = validate(rows)
    term = terminal_map(parts)
    assert {k for k, v in term.items() if v == "reset"} == {
        ("U3", "8"),
        ("TP05", "1"),
        ("RN2", "2"),
    }
    assert [term["RN1", i] for i in ("1", "8", "2", "7")] == [
        "want",
        "0",
        "window",
        "0",
    ]
    assert [term["RN8", i] for i in ("1", "8")] == ["kill", "v33"]
    assert [term["RN4", i] for i in ("1", "8", "2", "7", "3", "6")] == [
        "ce_n",
        "sys",
        "ce_gate",
        "0",
        "feed",
        "0",
    ]

    def start(version, action):
        d = replay.Driver(version)
        for op in (0, h.UNLOCK, 0, action):
            assert d.sample(op)["pair"] == "00"
        assert d.sample(gate=True)["pair"] == "00"
        assert d.sample(gate=True)["pair"] == "11"
        return d

    out = {}
    results = {}
    for variant in ("select", "mcu"):
        restored = []
        for action in (h.LOW, h.MID, h.HIGH):
            d = start(variant, action)
            d.guard.edge(True, h.ALLOW)
            pair = d.guard.edge(True, d.cpu.state.drives)
            restored.append(pair)
            assert d.sample(gate=True)["pair"] == (
                "00" if variant == "select" else "11"
            )
        out["restart_after_gap" if variant == "select" else "counterexample"] = restored
    for event in sorted(replay.EVENTS):
        d = start("select", h.LOW)
        trip = d.guard.edge(event != "release", h.FIRE, event)
        recovered = d.guard.edge(True, h.FIRE)
        assert (
            trip == recovered == "10"
            and abs(replay.socket(recovered, 0)["load_V"]) < 1e-3
        )
        results[event] = [trip, recovered]
    out.update(faults_held_off=len(results), trip_recovered=results)
    # Reset is modeled as loss of drive with settled external pulls. Retain the
    # latch object. Also try either order of the two externally biased pins.
    histories = []
    for interim in (h.ALLOW, 2, h.OFF):
        d = start("select", h.HIGH)
        transition = d.guard.edge(True, interim)
        reset = d.guard.edge(True, h.OFF)
        d.cpu.boot(0)
        held = d.sample(gate=True)["pair"]
        assert (
            d.cpu.state.mode == h.LOCKED
            and d.sample(h.UNLOCK, gate=True)["pair"] == "00"
        )
        for op in (0, h.UNLOCK, 0):
            assert d.sample(op)["pair"] == "00"
        assert d.sample(gate=True)["pair"] == "00"
        fresh = d.sample(gate=True)["pair"]
        assert transition in ("10", "00") and (reset, held, fresh) == ("00", "00", "11")
        histories.append([interim, transition, reset, held, fresh])
    out.update(
        reset_after_draw=reset,
        held_after_boot=held,
        fresh_after_unlock=fresh,
        reset_orders=histories,
    )
    d = start("select", h.LOW)
    d.guard.edge(True, h.OFF)
    d.cpu.boot(1)
    assert d.sample()["pair"] == "00" and d.cpu.state.mode == h.SERVICE
    sweep = limits.sweep()
    out.update(
        corners=sweep,
        false_matches=sum(x["false_match"] for x in sweep),
        nuisance=sum(x["nuisance"] for x in sweep),
    )
    cells = {}
    for fault in ("none", "CE-ground", "U12.14"):
        q = replay.charging(fault)
        cells[fault] = {
            k: round(-1000 * q[k]["cell_A"], 4)
            for k in ("active", "cold", "sample", "restore")
        }
        assert (
            cells[fault]["active"] > 400
            and cells[fault]["sample"] <= 0
            and cells[fault]["restore"] <= 0
        )
        assert (cells[fault]["cold"] > 400) == (fault != "none")
    out.update(
        signed_into_cell_mA=cells,
        cold_fault_charge_mA=cells["CE-ground"]["cold"],
        after_sample_charge_mA=cells["CE-ground"]["sample"],
    )
    return out


def passives(rows):
    parts = validate(rows)
    pins = terminal_map(parts)
    assert (
        pins["RN2", "7"] == "v33"
        and pins["RN2", "2"] == pins["U3", "8"] == pins["TP05", "1"] == "reset"
    )
    assert [(pins["RN11", str(i)], pins["RN11", str(9 - i)]) for i in range(1, 5)] == [
        ("cc1", "0"),
        ("0", "0"),
        ("0", "0"),
        ("cc2", "0"),
    ]

    # Project policy check, not a port-compliance claim. Use the real C charge state.
    def admits(cc1, cc2):
        controller = h.Policy()
        ctrl = h.Charge()
        inputs = {"cc1": cc1, "cc2": cc2, "bus": 3102}
        requests = []
        for ts, prime in [(0, 0), (0, 0), (372, 1), (801, 1), (472, 0)]:
            controller.tick(**inputs)
            requests.append(ctrl.tick(controller, inputs, ts, prime))
        return requests

    result = {}
    assert admits(1150, 1150) == admits(0, 0) == [0] * 5
    result["cc_valid_orientations"] = sum(
        admits(*x) == [0, 1, 3, 2, 6] for x in [(1150, 0), (0, 1150)]
    )
    # Type-C 2.4 tables 4-27/28. Electrical limits at the sink, both advertised
    # source implementations. ADC and leakage are sensitivities, not guarantees.
    for name, ua, du, high, low, dr in [
        ("default", 80, 0.2, 56000, 36000, 0.20),
        ("medium", 180, 0.08, 22000, 12000, 0.05),
        ("high", 330, 0.08, 10000, 4700, 0.05),
    ]:
        codes = set()
        volts = []
        for rd, sign, offset, leak, rail, err in product(
            (5049, 5151), (-1, 1), (0, 0.25), (-2e-6, 2e-6), (3.267, 3.333), (-24, 24)
        ):
            points = [(ua * 1e-6 * (1 + du * sign) + leak) * rd]
            for r, v in [
                (high, 4.75 if sign < 0 else 5.5),
                (low, 3.3 * (1 + sign * 0.05)),
            ]:
                rp = r * (1 - sign * dr)
                points.append(((v - offset) + leak * rp) * rd / (rd + rp))
            for v in points:
                volts.append(v)
                codes.add(design.old.control.adc(v, rail) + err)
        granted = sum(
            admits(*x)[-1] == 6 for code in codes for x in ((code, 0), (0, code))
        )
        result[name + "_false_grants" if name == "default" else name + "_grants"] = (
            granted
        )
        result[name + "_range"] = [
            round(min(volts), 6),
            round(max(volts), 6),
            min(codes),
            max(codes),
            2 * len(codes),
        ]
    # Rejected shortcut: one of two parallel 10k elements goes open on a default 80 uA source.
    wrong = design.old.control.adc(80e-6 * 10000)
    result["open_parallel_default_grants"] = sum(
        admits(*x)[-1] == 6 for x in ((wrong, 0), (0, wrong))
    )
    # Hypothetical independent allowances; the vendor plot is typical, not a lower bound.
    high = max(limits.rail(mask, 1) for mask in range(4))
    # WCH table 3-1: PA1/PA2 VIN <= VDD + 0.3 V. No credit for a clamp.
    # Reproduce healthy dead-battery source exposure separately from the powered screen.
    assert (
        pins["U3", "10"] == pins["J1", "4"] == "cc1"
        and pins["U3", "11"] == pins["J1", "10"] == "cc2"
    )
    # Digitized trace: x axis, y=0%, y=-20% and endpoints bracketing 3.3 V in PDF points.
    x = 96.48 + 3.3 * (251.64 - 96.48) / 25
    y = 464.70 + (x - 116.58) * (465.60 - 464.70) / (117.72 - 116.58)
    drop = 0.20 * (y - 460.38) / (478.32 - 460.38)
    result.update(
        unpowered_ideal_cc_V=round(330e-6 * 5100, 4),
        unpowered_abs_max_V=0.3,
        typical_bias_drop_percent=round(100 * drop, 2),
        illustrative_retention_uF=round(22 * 0.9 * 0.85 * (1 - drop), 3),
        reset_probe_retained=True,
        reset_previous_external_tau_us=round(10000 * 100e-9 * 1e6),
        effective_scenario_uF=round(22 * 0.90 * 0.85 * 0.90, 4),
        adverse_uF=round(22 * 0.90 * 0.85 * 0.55, 4),
        max_stored_uJ=round(0.5 * 22 * 1.10 * high**2, 4),
        previous_max_stored_uJ=round(0.5 * 20 * 1.10 * high**2, 4),
        rail_high_V=round(high, 6),
        ti_matrix_uF=[round(22 * 0.65, 3), round(22 * 1.20, 3)],
        matrix_upper_stored_uJ=round(0.5 * 22 * 1.2 * high**2, 4),
    )
    return result
