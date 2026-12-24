"""Generate the .36 review candidate from a byte-verified .35 scratch copy via KiCad MCP."""

import asyncio, csv, hashlib, uuid, os, sys, shutil
from pathlib import Path as P
from kicad_mcp import sexpr as sx
from kicad_mcp.server import mcp

A, g, v, d, cp, q = (
    sx.get_all,
    sx.get_first,
    sx.get_value,
    sx.dump_file,
    sx.clone,
    sx.Quoted,
)
base = P(sys.argv[1]).resolve()
dest = P("pocket-36")
src = P(__file__).parent
assert P.cwd().resolve().is_relative_to(P(os.environ["TMPDIR"]).resolve())
assert (
    hashlib.sha256((base / "Pocket.kicad_pcb").read_bytes()).hexdigest()
    == "1ae60b157f74ea6782b3e8580192c793aac7ccc4d364cbbf93395f5627d0e329"
)
lib = P(
    "/usr/share/kicad/footprints/Connector_JST.pretty/JST_PH_B2B-PH-SM4-TB_1x02-1MP_P2.00mm_Vertical.kicad_mod"
)
assert (
    hashlib.sha256(lib.read_bytes()).hexdigest()
    == "a56b5bd30ebe49d006ab78823913bb8a2016bd9f95ec4d3af6f67fe2347f872f"
)
name = ["JST_PH_2_1578", "JT_025_Lands"]
val = ["B2B-PH-SM4-TB(LF)(SN)", "103JT-025 lands"]
code = ["C160352", ""]
mpn = [val[0], ""]
ref = ["J102", "J103"]
pos = [(23.60, 52.21), (29.46, 49.16)]
nets = [["PACK", "GND"], ["TS", "GND"]]
names = [["POS", "NEG"], ["SENSE", "RETURN"]]
purpose = [
    "Adafruit 1578. JST circuit 1 positive; verify actual lead.",
    "Separate film NTC on battery. Bare pads, no paste.",
]
newid = lambda k: q(str(uuid.uuid5(uuid.NAMESPACE_URL, "CARTBOY/36/" + str(k))))


def read(p):
    return sx.load_file_checked(p)


def props(t):
    return {x[1]: x for x in A(t, "property")}


def prop(t, k, val):
    props(t)[k][2] = q(val)


def propall(t, j):
    for k, z in [
        ("Reference", ref[j]),
        ("Value", val[j]),
        ("MPN", mpn[j]),
        ("Purpose", purpose[j]),
        ("Description", purpose[j]),
        ("CandidateCode", code[j]),
        ("Release", "2c.36 | REVIEW ONLY"),
    ]:
        prop(t, k, z)


def shift(t, off):
    for key in ["at", "xy"]:
        for z in A(t, key):
            z[2] = str(round(float(z[2]) + off, 5))


def symbol(t, j, embedded):
    z = cp(t)
    z[1] = q(("Pocket:" if embedded else "") + name[j])
    prop(z, "Value", name[j])
    body, pins = A(z, "symbol")
    body[1] = q(name[j] + "_0_1")
    pins[1] = q(name[j] + "_1_1")
    g(g(body, "rectangle"), "end")[2] = "-7.62"
    pins.remove(A(pins, "pin")[1])
    for n, p in enumerate(A(pins, "pin")):
        if j:
            p[1] = "passive"
        g(p, "number")[1] = q(str(n + 1))
        g(p, "name")[1] = q(names[j][n])
    return z


def schematic():
    sl = dest / "Pocket.kicad_sym"
    slib = read(sl)
    file = dest / "Charge.kicad_sch"
    s = read(file)
    for library, embed in [(slib, False), (g(s, "lib_symbols"), True)]:
        (old,) = [i for i in A(library, "symbol") if i[1].endswith("JST_AUH_03")]
        library.remove(old)
        for j in range(2):
            library.append(symbol(old, j, embed))
    d(slib, sl)
    (old,) = [x for x in A(s, "symbol") if v(x, "lib_id") == "Pocket:JST_AUH_03"]
    s.remove(old)
    uids = []
    for j in range(2):
        i = cp(old)
        propall(i, j)
        prop(i, "Footprint", "Trial65:" + name[j])
        g(i, "lib_id")[1] = q("Pocket:" + name[j])
        i.remove(A(i, "pin")[1])
        A(i, "pin")[1][1] = q("2")
        g(g(g(i, "instances"), "project")[2], "reference")[1] = q(ref[j])
        if j:
            shift(i, 13.97)
            g(i, "uuid")[1] = newid("ntc")
            g(i, "in_bom")[1] = "no"
            for a in A(i, "property"):
                shift(a, 13.97)
            for p in A(i, "pin"):
                g(p, "uuid")[1] = newid("ntcpin" + p[1])
        uids.append(v(i, "uuid"))
        s.append(i)
    for i in A(s, "wire") + A(s, "global_label"):
        loc = A(g(i, "pts"), "xy") if i[0] == "wire" else [g(i, "at")]
        x, y = map(float, loc[0][1:3])
        if y == 72.39 and x in (50.8, 57.15):
            for r in loc:
                r[2] = "82.55"
        if y == 68.58 and x in (97.79, 104.14):
            z = cp(i)
            g(z, "uuid")[1] = newid("return" + i[0])
            s.append(z)
            if z[0] == "wire":
                shift(g(z, "pts"), 13.97)
            else:
                shift(z, 13.97)
    for i in A(s, "text"):
        if "Check the harness" in i[1]:
            i[1] = q(
                "J102: check polarity. J103: insulated probe on cell, no fixed resistor."
            )
            g(i, "at")[2] = "90.17"
        if "one protected pack" in i[1]:
            i[1] = q(
                "Adafruit 1578    /    500 mAh     •     J103 senses the pouch separately     •     SYS feeds the controller regulator"
            )
    d(s, file)
    for file in dest.glob("*.kicad_sch"):
        t = read(file)
        g(g(t, "title_block"), "rev")[1] = q("2c.36")
        d(t, file)
    return uids


def footprint(j):
    fp = read(base / "Trial65.pretty/Lead.kicad_mod")
    fp[1] = q(name[j])
    prop(fp, "Value", name[j])
    g(fp, "descr")[1] = q(purpose[j])
    rect = g(fp, "fp_rect")
    p = g(fp, "pad")
    fp.remove(rect)
    fp.remove(p)
    if j:
        g(rect, "start")[1:] = ["-1.41", "-1.08"]
        g(rect, "end")[1:] = ["1.41", "1.08"]
        fp.append(rect)
        for n, x in enumerate(["-0.9", "0.9"]):
            z = cp(p)
            z[1] = q(str(n + 1))
            g(z, "at")[1] = x
            g(z, "size")[1:] = ["0.86", "1.92"]
            g(z, "roundrect_rratio")[1] = "0.1"
            fp.append(z)
    else:
        g(fp, "attr")[1:] = ["smd"]
        ph = read(lib)
        for i in ph[2:]:
            if i[0] == "pad":
                if i[1] == "MP":
                    i[1] = q("")
                # Rectangular terminals per JST mounting-surface drawing, p.2.
                i[3] = "rect"
                i.remove(g(i, "roundrect_rratio"))
                fp.append(i)
            elif i[0] in ["fp_line", "fp_rect"] and v(i, "layer") in [
                "F.CrtYd",
                "F.Fab",
            ]:
                if v(i, "layer") == "F.CrtYd":
                    for k in ("start", "end"):
                        pt = g(i, k)
                        if pt[2] == "3.75":
                            pt[2] = "3.34"
                        if abs(float(pt[1])) in (4.48, 4.7):
                            pt[1] = str((1 if float(pt[1]) > 0 else -1) * 4.43)
                    if g(i, "start")[1:] == g(i, "end")[1:]:
                        continue
                fp.append(i)
    for no, i in enumerate(fp[2:]):
        if i[0] in ["property", "fp_line", "fp_rect", "pad"]:
            if not g(i, "uuid"):
                i.append(["uuid", q("")])
            g(i, "uuid")[1] = newid("lib" + str(j) + "/" + str(no))
    d(fp, dest / ("Trial65.pretty/" + name[j] + ".kicad_mod"))
    return fp


def route36(t):
    import json, itertools

    data = json.loads((src / "changes.json").read_text())
    rem = set(data["rm"])
    seg = A(t, "segment")[0]
    via = A(t, "via")[0]
    for r in A(t, "segment") + A(t, "via"):
        if v(r, "uuid") in rem:
            t.remove(r)
            rem.remove(v(r, "uuid"))
    assert not rem

    def vec(p):
        return [str(round(i + j, 6)) for i, j in zip(p, (100, 35))]

    for idx, (net, l, width, pts) in enumerate(data["add"]):
        if l == "V":
            r = cp(via)
            g(r, "at")[1:] = vec(pts[0])
            g(r, "size")[1] = str(width)
            g(r, "drill")[1] = str({0.45: 0.15, 0.6: 0.3}[width])
            g(r, "net")[1] = q(net)
            g(r, "uuid")[1] = newid("via" + str(idx))
            t.append(r)
        else:
            for k, (a, b) in enumerate(itertools.pairwise(pts)):
                r = cp(seg)
                g(r, "start")[1:] = vec(a)
                g(r, "end")[1:] = vec(b)
                g(r, "width")[1] = str(width)
                g(r, "net")[1] = q(net)
                g(r, "layer")[1] = q(l)
                g(r, "uuid")[1] = newid("track" + str(idx) + "/" + str(k))
                t.append(r)


def board(uids):
    file = dest / "Pocket.kicad_pcb"
    t = read(file)
    g(g(t, "title_block"), "rev")[1] = q("2c.36")
    (old,) = [i for i in A(t, "footprint") if props(i)["Reference"][2] == "J102"]
    t.remove(old)
    for j in range(2):
        fp = footprint(j)
        z = cp(old)
        z[1] = q("Trial65:" + name[j])
        propall(z, j)
        g(z, "descr")[1] = q(purpose[j])
        g(z, "path")[1] = q(v(old, "path").rsplit("/", 1)[0] + "/" + uids[j])
        g(z, "at")[1:] = [str(round(100 + pos[j][0], 4)), str(round(35 + pos[j][1], 4))]
        g(z, "attr")[1:] = g(fp, "attr")[1:]
        if j:
            g(z, "uuid")[1] = newid("sensor")
        z[2:] = [
            i
            for i in z[2:]
            if i[0] not in ["model", "pad", "fp_rect", "fp_line", "embedded_fonts"]
        ]
        for n, prop0 in enumerate(A(z, "property")):
            if j:
                g(prop0, "uuid")[1] = newid("f" + str(n))
        for n, u in enumerate(fp[2:]):
            if u[0] not in ["pad", "fp_line", "fp_rect"]:
                continue
            g(u, "uuid")[1] = newid("obj" + str(j) + "/" + str(n))
            for field in ["start", "end", "at"]:
                a = g(u, field)
                if a:
                    a[2] = str(-float(a[2]))
            if u[0] == "pad":
                a = g(u, "layers")
                a[1:] = [q(i.replace("F.", "B.")) for i in a[1:]]
                if u[1]:
                    ni = int(u[1]) - 1
                    u.extend(
                        [
                            ["net", q(nets[j][ni])],
                            ["pinfunction", q(names[j][ni])],
                            ["pintype", "passive" if j else "power_out"],
                        ]
                    )
            else:
                g(u, "layer")[1] = q(v(u, "layer").replace("F.", "B."))
            z.append(u)
        t.append(z)
    import json

    updates = json.loads((src / "legend.json").read_text())
    for a in A(t, "gr_text"):
        side = v(a, "layer")
        key = side[0] + a[1]
        pt = g(a, "at")
        x, y = map(float, pt[1:3])
        if (
            key not in updates
            or not side.endswith(".SilkS")
            or y < 80
            or x < 118
            or x > 131
        ):
            continue
        xx, yy, angle = updates.pop(key)
        pt[1:] = [str(round(100 + xx, 5)), str(round(35 + yy, 5)), str(angle)]
        if key == "BBAT":
            g(g(g(a, "effects"), "font"), "size")[1:] = ["0.8", "0.6"]
        if key == "FCARTBOY  32R":
            a[1] = q("CARTBOY  36R")
    assert not updates, updates
    for a in A(t, "gr_line"):
        if v(a, "layer") == "B.SilkS" and g(a, "start")[1:] == ["119.39", "86.235"]:
            for key in ["start", "end"]:
                r = g(a, key)
                r[1] = str(round(float(r[1]) - 0.11, 5))
                r[2] = str(round(float(r[2]) - 0.32, 5))
    # Keep the rear T cue with the new service lands, not the unrelated PH header.
    (battery_group,) = [r for r in A(t, "group") if r[1] == "J102 / guides"]
    (cue,) = [
        r
        for r in A(t, "gr_text")
        if r[1] == "T" and v(r, "uuid") in g(battery_group, "members")
    ]
    (anchor,) = [r for r in A(t, "footprint") if props(r)["Reference"][2] == "J103"]
    sensor_group = cp(battery_group)
    g(battery_group, "members").remove(v(cue, "uuid"))
    g(sensor_group, "members")[1:] = [v(anchor, "uuid"), v(cue, "uuid")]
    sensor_group[1] = q("J103 / guides")
    g(sensor_group, "uuid")[1] = newid("temp-legend")
    t.append(sensor_group)
    route36(t)
    d(t, file)


def write_tables():
    for file in ["pins", "parts"]:
        p = dest / (file + ".csv")
        reader = csv.DictReader(p.open())
        rows = list(reader)
        out = []
        for r in rows:
            if r["ref"] != "J102":
                out.append(r)
                continue
            if file == "pins" and r["pin"] != "1":
                continue
            for j in range(2):
                if file == "pins":
                    for n in range(2):
                        out.append(dict(ref=ref[j], pin=n + 1, net=nets[j][n]))
                else:
                    out.append(
                        dict(
                            r,
                            ref=ref[j],
                            fit="bare" if j else "fit",
                            qty=0 if j else 1,
                            value=val[j],
                            mpn=mpn[j],
                            code=code[j],
                            maker="" if j else "JST",
                            footprint="Trial65:" + name[j],
                            purpose=purpose[j],
                            origin="2c.36",
                        )
                    )
        with p.open("w") as ff:
            c = csv.DictWriter(ff, reader.fieldnames, lineterminator="\n")
            c.writeheader()
            c.writerows(out)
    p = dest / "models.csv"
    p.write_text(
        "".join(
            s
            for s in p.read_text().splitlines(True)
            if not s.startswith("JST_AUH_03.step,")
        )
    )
    for sub in ["Shapes/JST_AUH_03.step", "Trial65.pretty/JST_AUH_03.kicad_mod"]:
        (dest / sub).unlink()


@mcp.tool()
def ph36() -> dict:
    shutil.copytree(base, dest)
    uids = schematic()
    board(uids)
    write_tables()
    return {"status": "review only", "candidate": str(dest)}


if __name__ == "__main__":
    print(asyncio.run(mcp.call_tool("ph36", {})).structured_content)
