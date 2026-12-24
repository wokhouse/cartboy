"""Inject Semitec JT table points and interpolations into both original .35 C controllers."""

import sys, csv, math, itertools, subprocess
from pathlib import Path as P


# p.9, 103JT column in kOhm. Log R vs reciprocal kelvin interpolated only at 19, 19.5.
def sense(t):
    lookup = {0: 27.70, 10: 18.07, 20: 12.11, 25: 10.0, 30: 8.301, 40: 5.811, 50: 4.147}
    if t in lookup:
        return lookup[t]
    assert t in (19, 19.5)
    z = (1 / (273.15 + t) - 1 / 283.15) / (1 / 293.15 - 1 / 283.15)
    return math.exp(math.log(18.07) * (1 - z) + math.log(12.11) * z)


def send(name, items):
    payload = "".join(" ".join(map(str, line)) + "\n" for line in items)
    r = subprocess.run(
        [sys.argv[1]], input=payload, text=True, stdout=subprocess.PIPE, check=False
    )
    print(name, r.stdout.strip())
    assert (
        r.returncode == 0 and r.stdout.strip() == f"sequences={len(items)} mismatches=0"
    )


states = []
nominal = []
bound = []
denied = []
for t in [0, 10, 19, 19.5, 20, 25, 40, 50]:
    ntc = sense(t)
    ok = int(t in (19, 19.5, 20, 25))
    ratio = ntc / (ntc + 47)
    for drive, drop in [(4100, 300), (4600, 400), (5250, 250)]:
        bus = round((drive + drop) * 5.1 / 105.1)
        mv = round(drive * ratio)
        run = round(38 * ntc)
        code = round(1024 * ratio)
        states.append([t, round(ntc, 5), drive, bus, mv, code, run, ok])
        nominal.extend((side, bus, mv, code, run, 0, ok) for side in [0, 1])
        if t == 25:
            for side in [0, 1]:
                denied.extend(
                    [(side, bus, 0, 0, 0, 0, 0), (side, bus, drive, 1023, 2000, 0, 0)]
                )
    if not ok:
        continue
    for (d, drop), r, b, rb, up, dn, c, e, side in itertools.product(
        [(4100, 300), (4100, 450), (4600, 150), (4600, 450), (5250, 150), (5250, 250)],
        *[(0.99, 1.01)] * 5,
        (36.5, 39.5),
        (-1, 1),
        (0, 1),
    ):
        # Sensitivity around data sheet table, not limits on a fitted sensor.
        x = ntc * r * math.exp(3435 * (b - 1) * (1 / (273.15 + t) - 1 / 298.15))
        y = x / (x + 47 * rb)
        bus = round((d + drop) * 5.1 * dn / (100 * up + 5.1 * dn)) - 3 * e
        bound.append(
            (
                side,
                bus,
                round(d * y) + 5 * e,
                round(1024 * y) + 5 * e,
                round(c * x) + 5 * e,
                0,
                1,
            )
        )
send("nominal", nominal)
send("open/short", denied)
send("sensitivity", bound)
with open("temperature.csv", "w") as fp:
    out = csv.writer(fp, lineterminator="\n")
    out.writerow(
        [
            "degC",
            "R_kohm",
            "drive_mV",
            "bus_mV",
            "test_mV",
            "ratio_code",
            "active_mV",
            "both_accepted",
        ]
    )
    out.writerows(states)
