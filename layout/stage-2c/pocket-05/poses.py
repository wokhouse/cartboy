"""2c.05: absolute board poses in front coordinates. Use rigid transforms for local banks."""

import math

SLOT = (7.65, 36.85, 29.10, 38.65)
GUIDES = {
    ("F", 1.49, 4.6): (1.49, 1.93, 33.01, 35.65),
    ("F", 3.38, 9.13): (3.38, 3.38, 31.12, 31.12),
    ("F", 0.9, -0.2): (0.85, -0.85, 3.95, 3.05),
    ("F", 4.8, -1.8): (5.4, 35.65, 29.30, 38.65),
    ("F", 30.3, 0.2): (12.5, 39.64, 16.50, 43.78),
    ("B", 30.5, 0.3): (12.75, 39.74, 16.60, 44.69),
    ("B", 8.55, -1.8): (8.90, 25.60, 26.10, 37.75),
    ("B", 7.3, 8.15): (7.3, 22.60, 27.20, 25.60),
    ("B", 14.08, 21.4): (3.22, 11.02, 6.51, 18.15),
}


def targets(sites):
    goals = {}

    def setp(ref, x, y, a=None, side=None):
        s = sites[ref]
        goals[ref] = (
            round(x, 6),
            round(y, 6),
            a if a is not None else s["deg"],
            side or s["face"],
        )

    def island(refs, to_x, to_y, angle=0, mirror=False):
        first, *_ = refs.split()
        u, v = sites[first]["xy"]
        co = round(math.cos(math.radians(angle)))
        sn = round(math.sin(math.radians(angle)))
        for r in refs.split():
            s = sites[r]
            x, y = s["xy"]
            dx = x - u
            dy = y - v
            if mirror:
                dx = -dx
            a = (180 - s["deg"] if mirror else s["deg"]) + angle
            setp(
                r,
                to_x + dx * co + dy * sn,
                to_y - dx * sn + dy * co,
                a % 360,
                "B" if mirror else None,
            )

    # The tail folds south. Rotate the socket, not the logical contact assignments.
    island("J2 C24 C30 R19 R20", 17.25, 17.55, 180)
    setp("R21", 32.05, 14.60)
    setp("C24", 26.49, 13.2, 0)
    setp("C30", 23.50, 13.2, 180)
    setp("R19", 21.25, 13.2, 0)
    setp("R20", 19.05, 13.2, 0)
    setp("R22", 29.65, 14.60, 180)
    setp("D101", 2.40, 1.72)
    # Turn the game regulator and its input bank as one. R5 follows the bank.
    island("U2 L2 C18 C19 C20 C21 C22 C23 R17 R18", 9.15, 6.12, -90)
    setp("R5", 5.9, 2.47, 90)
    island("C102 L101 U101 C101 R104 C104 R101 RN109", 5.10, 16.85, 180)
    setp("R3", 8.05, 16.15)
    setp("C104", 10.95, 18.36, 0)
    setp("R101", 14.30, 18.36, 0)
    setp("R104", 14.70, 20.09, 0)
    setp("RN109", 14.74, 23.65)
    setp("P101", 4.86, 16.4)
    setp("P102", 4.86, 12.80)
    setp("J102", 3.31, 22.08, 0)
    island("U105 C110 C111 C112", 9.0, 42.99)
    setp("R111", 5.85, 39.05, 180)
    setp("R112", 2.38, 39.05, 180)
    setp("RN104", 18.29, 41.75)
    island("U106 L102 C113 C114 C115", 10.85, 51.55)
    # Free both sides of the passage, and keep the vent to the right of the cross.
    island("U104 C109", 14.50, 42.29)
    island("U103 C106 C108", 25.39, 43.63, mirror=True)
    setp("RN102", 24.86, 41.30, 180, "F")
    setp("RN103", 21.22, 41.30, 90, "F")
    setp("RN2", 3.5, 30.07)
    island("U7 C33 C34", 19.0, 33.78, 0)
    # Same two columns on 2.54 mm pitch, turn the service comb across the base.
    island("TP101 TP102 TP103 TP104 TP105 TP106 TP107", 29.8, 50.95, -90)
    island("U3 C25 C26 R8", 25.17, 30.35, 90)
    setp("U5", 3.36, 24.82, 0, "F")
    setp("C29", 6.61, 24.82, 0, "F")
    for r, x, y, a in [
        ("R13", 2.15, 22.26, 0),
        ("R14", 4.57, 22.26, 180),
        ("R16", 2.15, 20.85, 0),
        ("R15", 4.57, 20.85, 180),
    ]:
        setp(r, x, y, a, "F")
    setp("RN111", 16.96, 34.49, 90)
    setp("RN113", 21.00, 34.55, 90)
    return goals
