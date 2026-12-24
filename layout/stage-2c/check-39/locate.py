"""Make a searchable component-side locator; every ref is centered on the footprint origin."""

import csv
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "check-33"))
from shape import Face, board, mirror, sh, vx

out = []


def put(st):
    out.append(st)


def trace(g):
    return " ".join(
        "M" + " ".join(f"{x:.4f},{y:.4f}" for x, y in ring.coords) + "Z"
        for r in sh.get_parts(g)
        if r.geom_type == "Polygon" and not r.is_empty
        for ring in [r.exterior, *r.interiors]
    )


def make():
    rows = {
        v["ref"]: v for v in csv.DictReader(Path("key.csv").read_text().splitlines())
    }
    put(
        '<svg xmlns="http://www.w3.org/2000/svg" width="2500" height="2170" viewBox="0 0 78 67.7">'
    )
    put("<title>CARTBOY • 2c.39 — parts and bare contacts</title>")
    put("""<style>
        text {font-family:DejaVu Sans Mono,monospace;text-anchor:middle;fill:#fffcf5}
        .mark {cursor:crosshair;outline:none}
        .mark text {font-size:.58px;font-weight:bold;fill:#121028}
        .mark:hover rect,.mark:focus rect,.mark:target rect {stroke:#ff7192;stroke-width:.10}
        .trace {display:none;pointer-events:none}
        .ink {fill:#ff95ab;stroke:#160e12;stroke-width:.16;paint-order:stroke fill}
        """)
    for k in rows:
        # Prefer pointing over keyboard focus, then fall back to a URL fragment.
        put(f"#{k}:hover ~ #trace-{k} {{display:inline}}")
        put(
            f"svg:not(:has(.mark:hover)) #{k}:focus ~ #trace-{k},"
            f"svg:not(:has(.mark:hover,.mark:focus)) #{k}:target ~ #trace-{k} {{display:inline}}"
        )
    put("</style>")
    put('<rect width="78" height="67.7" fill="#160e12"/>')
    seen = set()
    for idx, s in enumerate("FB"):
        f = Face(sys.argv[2], s)
        face = ("FRONT", "REAR")[idx]
        ox = (2.85, 40.65)[idx]
        put(
            f'<g transform="translate({ox} 6)"><text x="17.25" y="-2.17" style="font-size:1.17px;font-weight:bold">{face}   /   CARTBOY  2c.39</text>'
        )
        put(f'<path fill="#701426" fill-rule="evenodd" d="{trace(board)}"/>')
        put(
            '<rect x="5.95" y="36.85" rx="0.9" width="22.6" height="1.8" fill="#160e12"/>'
        )
        put(f'<path d="{trace(mirror(f.geom["mask"], s))}" fill="#ad834c"/>')
        put(f'<path d="{trace(mirror(f.geom["drill"], s))}" fill="#160e12"/>')
        for n, (x, y) in enumerate(
            ((2.75, 2.75), (31.75, 2.75), (2.75, 53.75), (31.75, 53.75)), 1
        ):
            x = vx(x, s)
            put(
                f'<text x="{x}" y="{y + 0.27}" style="font-size:.72px;fill:#f5d1ca">H{n}</text>'
            )
        targets = []
        overlays = []
        # Match repeated pad abbreviations by plotted centre, not just by name.
        printed = {}
        for word, outline in f.words:
            # Mirror the centre *after* measuring, as in verify_ink.py.
            x, y = outline.envelope.centroid.coords[0]
            key = (word, round(vx(x, s), 4), round(y, 4))
            assert key not in printed
            printed[key] = mirror(outline, s)
        for k, rec in f.parts.items():
            if k not in f.bodies:
                continue
            x, y, u, v = mirror(f.bodies[k], s).bounds
            put(
                f'<rect x="{x:.3f}" y="{y:.3f}" width="{u - x:.3f}" height="{v - y:.3f}" rx=".06" fill="#201114" fill-opacity=".68" stroke="#ffb5a8" stroke-width=".046"/>'
            )
        for k, rec in f.parts.items():
            assert k not in seen
            seen.add(k)
            row = rows[k]
            x, y = map(float, (row["mm_x"], row["mm_y"]))
            u, v = map(float, (row["ink_x"], row["ink_y"]))
            fill = (
                ("#7df5d5" if k[0] in "UJDQYS" else "#f7efff")
                if k in f.bodies
                else "#ffcc73"
            )
            a = 90 if (k.startswith(("R", "C"))) and rec["angle"] % 180 else 0
            # Use the long axis of the nominal package, not the library's zero-angle convention.
            if k in f.bodies:
                l, t, r, b = f.bodies[k].bounds
                a = 90 if (b - t) > (r - l) * 1.18 and (r - l) < 2.1 else 0
            w = 0.36 * len(k) + 0.13
            h = 0.65
            targets.append((k, x, y, w if a == 0 else h, h if a == 0 else w))
            detail = html.escape(
                " · ".join(
                    [
                        k,
                        rec["value"],
                        rec["mpn"] or rec["purpose"],
                        "ink: " + row["silk"] + " " + row["cue"],
                    ]
                )
            )
            put(
                f'<g class="mark" id="{k}" tabindex="0" aria-label="{detail}"><title>{detail}</title><g transform="translate({x} {y}) rotate({-a})"><rect x="{-w / 2}" y="-.325" width="{w}" height=".65" rx=".09" fill="{fill}"/><text y=".201">{k}</text></g></g>'
            )
            glyph = printed.pop((row["silk"], u, v))
            overlays.append(
                f'<g class="trace" id="trace-{k}" aria-hidden="true">'
                f'<path d="M{x},{y} L{u},{v}" stroke="#ff7192" stroke-width=".10"/>'
                f'<path class="ink" fill-rule="evenodd" d="{trace(glyph)}"/></g>'
            )
        # Keep the entire guide and the selected ink above later component tags.
        for guide in overlays:
            put(guide)
        for i, (k, x, y, w, h) in enumerate(targets):
            for j, a, b, c, d in targets[:i]:
                assert abs(x - a) >= (w + c) / 2 or abs(y - b) >= (h + d) / 2, (
                    "locator collision",
                    k,
                    j,
                )
        put("</g>")
    assert seen == set(rows) and len(rows) == 162
    put(
        '<text x="39" y="65.24" style="font-size:.72px;fill:#ffd7ca">FOOTPRINT CENTERS   /   HOVER, TAP OR TAB TO SEE SILK   /   NO BUILD OR POWER</text></svg>'
    )
    Path("locator.svg").write_text(chr(10).join(out) + chr(10))


if __name__ == "__main__":
    make()
