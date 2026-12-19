"""Exchange two summary labels without invalidating the cached grand total."""

from io import BytesIO
from zipfile import ZipFile

from workbook import OUTPUT, verify


def swap(lhs, rhs, diagnosis):
    broken = BytesIO()
    with ZipFile(OUTPUT) as book, ZipFile(broken, "w") as out:
        for name in book.namelist():
            data = book.read(name)
            if name == "xl/worksheets/sheet1.xml":
                import re

                def index(addr, data=data):
                    (num,) = re.findall(
                        rb'<c r="' + addr + rb'"[^>]+><v>([0-9]+)</v>', data
                    )
                    return num

                a, b = index(lhs), index(rhs)
                assert a != b
                for addr, new in ((lhs, b), (rhs, a)):
                    data = re.sub(
                        rb'(<c r="' + addr + rb'"[^>]+><v>)[0-9]+',
                        rb"\g<1>" + new,
                        data,
                    )
            out.writestr(name, data)
    try:
        verify(broken.getvalue())
    except AssertionError as exc:
        if exc.args != (diagnosis,):
            raise
        print("rejected label swap:", diagnosis)
    else:
        raise AssertionError("incorrect block labels passed")


if __name__ == "__main__":
    swap(b"A5", b"A6", "summary label A5")
    swap(b"C4", b"D4", "summary headings")
