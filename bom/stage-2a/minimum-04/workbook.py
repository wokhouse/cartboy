"""Optional review workbook regenerated from the one CSV register, with cached totals."""

import sys
from datetime import datetime
from io import BytesIO
from json import loads

import openpyxl
import xlsxwriter

import inventory as inv

ROOT = inv.HERE
OUTPUT = ROOT / "non-passive-bom.xlsx"


def sheets():
    lookup = {q["code"]: q["unit_USD"] for q in inv.rows(ROOT / "pricing.csv")}
    all_rows = [dict(**p, unit_USD=lookup[p["code"]]) for p in inv.read_parts()]
    return [
        ("non-passive", inv.rows(ROOT / "non-passive-bom.csv")),
        ("all placements", all_rows),
        ("external", inv.rows(ROOT / "external.csv")),
        ("JST harness", inv.rows(ROOT / "harness.csv")),
        ("pooled cost", inv.rows(ROOT / "pricing.csv")),
        ("area", inv.rows(ROOT / "area.csv")),
        ("battery scenarios", inv.rows(ROOT / "charge-corners.csv")),
    ]


def build():
    data = BytesIO()
    book = xlsxwriter.Workbook(data, {"in_memory": True, "strings_to_urls": False})
    book.set_properties(
        {"title": "minimum-04 | simulation register", "created": datetime(2026, 12, 18)}
    )

    def fmt(**kw):
        return book.add_format(
            {"font_name": "Aptos", "font_size": 11, "valign": "vcenter", **kw}
        )

    title = fmt(
        bold=True, bg_color="#122E40", font_color="#FFFFFF", font_size=15, indent=1
    )
    head = fmt(bold=True, bg_color="#01675A", font_color="#FFFFFF", indent=1)
    note = fmt(font_color="#526779", bg_color="#EFF4F5", indent=1, text_wrap=True)
    bands = ["#FFFFFF", "#F3F8F8", "#FFEFD9", "#D6EEE8"]
    style = {
        (n, kind): fmt(
            bg_color=color,
            font_color="#112D42",
            indent=1,
            bold=n == 3,
            text_wrap=kind == "text",
            num_format={"usd": '"$"0.00000', "dec": "0.00", "int": "0"}.get(
                kind, "General"
            ),
        )
        for n, color in enumerate(bands)
        for kind in ("usd", "dec", "int", "text")
    }

    def tab(name, last):
        w = book.add_worksheet(name)
        w.hide_gridlines(2)
        w.set_row(0, 34)
        w.merge_range(
            0,
            0,
            0,
            last,
            "minimum-04   /   " + name + "    ·    simulation only",
            title,
        )
        w.set_landscape()
        w.fit_to_pages(1, 0)
        w.repeat_rows(0, 1)
        return w

    m = tab("summary", 3)
    for col, width in enumerate((27, 19, 23, 23)):
        m.set_column(col, col, width)
    m.set_row(1, 30)
    m.merge_range(
        "A2:D2",
        "parts consumed per board at a five-board quantity · USD · no assembly, external hardware or fees",
        note,
    )
    m.write_row("A4", ["function", "placements", "per board", "zones (mm²)"], head)
    totals = [0.0, 0.0, 0.0]
    for row, b in enumerate(inv.rows(ROOT / "budget.csv"), 4):
        m.set_row(row, 24)
        m.write(row, 0, b["block"], style[row % 2, "text"])
        for col, (field, kind) in enumerate(
            [("positions", "int"), ("cost_USD", "usd"), ("zones_mm2", "dec")], 1
        ):
            val = float(b[field])
            totals[col - 1] += val
            m.write(row, col, val, style[row % 2, kind])
    m.write("A11", "total", style[3, "text"])
    m.set_row(10, 27)
    for col, (letter, kind) in enumerate(
        zip("BCD", ["int", "usd", "dec"], strict=True), 1
    ):
        m.write_formula(
            10,
            col,
            f"=SUM({letter}5:{letter}10)",
            style[3, kind],
            round(totals[col - 1], 6),
        )
    s = loads((ROOT / "results.json").read_text())
    for rn, msg in enumerate(
        [
            "area allowance incl. nine bare contacts and routing: "
            + str(s["area_mm2"]["planning"])
            + " mm². not a layout.",
            "orange: U4 process conditional. The part is counted and priced. pressure transfer remains unmeasured.",
            "prices reflect stored catalog tiers. minimum quantities and loss scenarios appear in pooled cost.",
        ],
        12,
    ):
        m.set_row(rn, 32)
        m.merge_range(rn, 0, rn, 3, msg, note)
    for name, data_rows in sheets():
        cols = list(data_rows[0])
        w = tab(name, len(cols) - 1)
        w.write_row(1, 0, cols, head)
        w.set_row(1, 25)
        w.freeze_panes(2, 2)
        w.autofilter(1, 0, len(data_rows) + 1, len(cols) - 1)
        for n, key in enumerate(cols):
            width = max(len(key), *(len(r[key]) for r in data_rows)) + 5
            w.set_column(n, n, max(12, min(width, 46)))
        for rn, r in enumerate(data_rows, 2):
            mark = 2 if r.get("code") == "C49230424" else rn % 2
            w.set_row(
                rn, 46 if name in ("external", "non-passive", "all placements") else 23
            )
            for col, key in enumerate(cols):
                typ = (
                    "usd"
                    if key.endswith("_USD")
                    else "dec"
                    if key
                    in (
                        "width_mm",
                        "height_mm",
                        "mm2",
                        "minutes",
                        "rs",
                        "current_A",
                        "peak_usb_A",
                        "pre_minutes",
                        "to_cv_minutes",
                    )
                    else "int"
                    if key in ("qty5", "stock", "minimum", "loss", "patch")
                    or key.endswith("_n")
                    else "text"
                )
                w.write(
                    rn,
                    col,
                    r[key] if typ == "text" else float(r[key]),
                    style[mark, typ],
                )
    book.close()
    return data.getvalue()


def verify(source):
    values = openpyxl.load_workbook(BytesIO(source), data_only=True)
    formulas = openpyxl.load_workbook(BytesIO(source), data_only=False)
    assert formulas["summary"]["C11"].value == "=SUM(C5:C10)"
    assert values["summary"]["C11"].value == float(
        loads((ROOT / "results.json").read_text())["cost_per_board"]["consumed"]
    )
    for title, rows in sheets():
        w = values[title]
        assert w.max_row == len(rows) + 2
        for rn, row in enumerate(rows, 3):
            for col, val in enumerate(row.values(), 1):
                got = w.cell(rn, col).value
                if isinstance(got, (float, int)):
                    assert abs(got - float(val)) < 1e-9
                else:
                    assert got == val, (rn, col, got, val)
    print("worksheet values and cached totals match, sheets:", len(values.sheetnames))


if __name__ == "__main__":
    if sys.argv[1:] == ["--emit"]:
        payload = build()
        verify(payload)
        with OUTPUT.open("xb") as f:
            f.write(payload)
    verify(OUTPUT.read_bytes())
