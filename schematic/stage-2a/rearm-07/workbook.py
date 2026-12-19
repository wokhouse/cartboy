"""Optional review workbook regenerated from the one CSV register, with cached totals."""

import sys
from datetime import datetime
from decimal import Decimal as D
from io import BytesIO

import openpyxl
import xlsxwriter

from check import BASE as PRIOR
from check import HERE as ROOT
from check import rows as read_rows
from register import reports as saved_tables
from register import tables, totals

OUTPUT = ROOT / "non-passive-bom.xlsx"


def sheets():
    for name, text in saved_tables().items():
        if (ROOT / name).read_text() != text:
            raise ValueError("stale: " + name)
    lookup = {q["code"]: q["unit_USD"] for q in read_rows(ROOT / "pricing.csv")}
    all_rows = [
        dict(**p, unit_USD=lookup[p["code"]]) for p in read_rows(ROOT / "parts.csv")
    ]
    return [
        ("non-passive", read_rows(ROOT / "non-passive-bom.csv")),
        ("all placements", all_rows),
        ("external", read_rows(PRIOR / "external.csv")),
        ("JST harness", read_rows(PRIOR / "harness.csv")),
        ("pooled cost", read_rows(ROOT / "pricing.csv")),
    ]


def build():
    data = BytesIO()
    book = xlsxwriter.Workbook(
        data,
        {"in_memory": True, "strings_to_urls": False, "strings_to_formulas": False},
    )
    book.set_properties(
        {"title": "rearm-07 | held schematic", "created": datetime(2026, 12, 19)}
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
            "rearm-07   /   " + name + "    ·    review only",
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
        "USD per board at five · no assembly, board, external hardware or fees",
        note,
    )
    m.write_row("A4", ["function", "placements", "consumed", "with losses"], head)
    subtotal = [0.0, 0.0, 0.0]
    placements = read_rows(ROOT / "parts.csv")
    # Split a pooled order's loss/multiples across blocks by fitted quantity.
    share = {
        r["code"]: D(r["pooled_USD"]) / D(r["qty5"])
        for r in read_rows(ROOT / "pricing.csv")
    }
    for row, b in enumerate(read_rows(ROOT / "budget.csv"), 4):
        b["pooled"] = sum(
            share[x["code"]] for x in placements if x["block"] == b["block"]
        )
        m.set_row(row, 24)
        m.write(row, 0, b["block"], style[row % 2, "text"])
        for col, (field, kind) in enumerate(
            [("positions", "int"), ("cost_USD", "usd"), ("pooled", "usd")], 1
        ):
            val = float(b[field])
            subtotal[col - 1] += val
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
            round(subtotal[col - 1], 8),
        )
    for rn, msg in enumerate(
        [
            "HOLD. U9/U13/U14/R32 lands withheld. U14 Standard only. Do not populate 03c from this list.",
            "Pooled at five; shared codes allocate excess pieces across blocks in proportion to use.",
            "U4 process conditional (amber). The JST lead set, sensor, battery and output are unqualified.",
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
                rn, 82 if name in ("external", "non-passive", "all placements") else 46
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
    placements = read_rows(ROOT / "parts.csv")
    reports = tables(placements)
    expected = totals(reports)
    for wb in (values, formulas):
        assert [cell.value for cell in wb["summary"][4][:4]] == [
            "function",
            "placements",
            "consumed",
            "with losses",
        ], "summary headings"
        assert wb["summary"]["A11"].value == "total", "summary total"
    for rn, block in enumerate(reports["budget.csv"], 5):
        refs = {p["ref"] for p in placements if p["block"] == block["block"]}
        cost = D(0)
        for line in reports["pricing.csv"]:
            shared = refs.intersection(line["refs"].split())
            cost += len(shared) * line["pooled_USD"] / line["qty5"]
        a, b, c, d = values["summary"][rn][:4]
        assert a.value == block["block"], f"summary label A{rn}"
        assert b.value == block["positions"]
        assert abs(c.value - float(block["cost_USD"])) < 1e-8
        assert abs(d.value - float(cost)) < 1e-8
        assert all(cell.data_type != "f" for cell in formulas["summary"][rn][:4])
    for col, want in zip("BCD", (109, *expected), strict=True):
        cell = col + "11"
        assert formulas["summary"][cell].value == f"=SUM({col}5:{col}10)"
        assert abs(values["summary"][cell].value - float(want)) < 1e-8
        assert (
            abs(
                sum(values["summary"][f"{col}{i}"].value for i in range(5, 11))
                - float(want)
            )
            < 1e-8
        )
    for title, rows in sheets():
        w = values[title]
        assert w.max_row == len(rows) + 2
        assert [cell.value for cell in w[2]] == list(rows[0])
        assert all(c.data_type != "f" for line in formulas[title] for c in line)
        for rn, row in enumerate(rows, 3):
            for col, val in enumerate(row.values(), 1):
                got = w.cell(rn, col).value
                if type(got) in (float, int):
                    assert abs(got - float(val)) < 1e-9
                else:
                    assert got == val, (rn, col, got, val)
    print("worksheet values and cached totals match, sheets:", len(values.sheetnames))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if sys.argv[1:] == ["--emit"]:
        payload = build()
        verify(payload)
        with OUTPUT.open("xb") as f:
            f.write(payload)
    verify(OUTPUT.read_bytes())
