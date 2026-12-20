"""Check the pages that a reviewer sees rather than PDF timestamps."""

import sys
from pathlib import Path

import pymupdf as pdf


def verify(path):
    with (
        pdf.open(Path(__file__).with_name("Pocket.pdf")) as stored,
        pdf.open(path) as fresh,
    ):
        assert len(stored) == len(fresh) == 8
        for i, (a, b) in enumerate(zip(stored, fresh, strict=True), 1):
            assert (
                a.rect == b.rect and a.get_pixmap().samples == b.get_pixmap().samples
            ), ("page", i)
            if i == 1:
                for p in (a, b):
                    assert {
                        x["page"] for x in p.get_links() if x["kind"] == pdf.LINK_GOTO
                    } == set(range(1, len(stored)))
        print("8 rendered pages match, with links to all 7 child sheets.")


if __name__ == "__main__":
    verify(sys.argv[1])
