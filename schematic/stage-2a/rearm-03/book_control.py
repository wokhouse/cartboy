"""Exchange two summary labels without invalidating the cached grand total."""

from io import BytesIO
from zipfile import ZipFile

from workbook import OUTPUT, verify


def main():
    broken = BytesIO()
    with ZipFile(OUTPUT) as book, ZipFile(broken, "w") as out:
        for name in book.namelist():
            data = book.read(name)
            if name == "xl/worksheets/sheet1.xml":
                import re

                a, b = re.findall(rb'<c r="A[56]"[^>]+><v>([0-9]+)</v>', data)
                assert a != b
                for addr, new in ((b"A5", b), (b"A6", a)):
                    data = re.sub(
                        rb'(<c r="' + addr + rb'"[^>]+><v>)[0-9]+',
                        rb"\g<1>" + new,
                        data,
                    )
            out.writestr(name, data)
    try:
        verify(broken.getvalue())
    except AssertionError as exc:
        if exc.args != ("summary label A5",):
            raise
        print("rejected exchanged summary labels")
    else:
        raise AssertionError("incorrect block labels passed")


if __name__ == "__main__":
    main()
