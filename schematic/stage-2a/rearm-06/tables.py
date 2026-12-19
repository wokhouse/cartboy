"""Render deterministic tables in recorded field order."""

import csv
import io


def serialize(table):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=table[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(table)
    return buf.getvalue()
