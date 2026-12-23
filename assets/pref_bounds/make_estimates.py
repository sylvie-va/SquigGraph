#!/usr/bin/env python3
"""Generates the estimated preference bounds for different measurement rigs.

These are SquigGraph's own estimates. They are computed only from the target
files in this repository, not from anyone else's bounds:

    centre = average of the preference targets for the rig, minus the rig's
             diffuse field (DF), aligned at 300-1000 Hz and smoothed
    bounds = centre +/- TOLERANCE (hand-picked, edit to taste)

Run from anywhere: python3 assets/pref_bounds/make_estimates.py
"""
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# Allowed deviation from the centre: (Hz, dB), interpolated in between.
# Tight in the mids, wide where taste (bass) or ears and fit (treble) vary most.
TOLERANCE = [(20, 3), (80, 2.5), (200, 1.5), (400, 1), (1000, 1.2),
             (2000, 1.8), (4000, 2.8), (8000, 3.5), (20000, 4)]

HARMAN_OE = ["Harman 2013 OE", "Harman 2015 OE", "Harman 2018 OE"]

# name: (data directory, preference targets, DF, extra tolerance, from 3 kHz to full at 6 kHz)
RIGS = {
    # Assumes JM-1 is a fair stand-in for the 5128's in-ear DF
    "Bounds 5128 IEM": ("data", ["Harman 2019 (5128)", "SoundGuys"], "JM-1", 0),
    "Bounds KEMAR": ("data_hp", HARMAN_OE, "KEMAR DF", 0),
    # No over-ear 5128 targets here, so this assumes that preference relative to
    # the DF carries over from KEMAR, with more leeway where the rigs differ most
    "Bounds 5128 OE": ("data_hp", HARMAN_OE, "KEMAR DF", 1.5),
}

LAST_FREQ = 12500       # targets are unreliable above this; hold the value
SMOOTHING_OCTAVES = 0.5  # standard deviation of the Gaussian
FREQS = [20 * 2 ** (i / 48) for i in range(480)]


def load(directory, target):
    points = []
    path = ROOT / directory / "targets" / f"{target} Target.txt"
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            freq, db = map(float, line.replace(",", " ").replace(";", " ").split()[:2])
        except ValueError:
            continue  # header
        points.append((freq, db))
    return sorted(points)


def interp(points, freq):
    if freq <= points[0][0]:
        return points[0][1]
    for (f0, v0), (f1, v1) in zip(points, points[1:]):
        if freq <= f1:
            return v0 + (v1 - v0) * math.log(freq / f0) / math.log(f1 / f0)
    return points[-1][1]


def smooth(values):
    weights = [math.exp(-((i / 48 / SMOOTHING_OCTAVES) ** 2) / 2) for i in range(97)]
    result = []
    for i in range(len(values)):
        near = [(weights[abs(k)], values[min(max(i + k, 0), len(values) - 1)])
                for k in range(-96, 97)]
        result.append(sum(w * v for w, v in near) / sum(w for w, _ in near))
    return result


def main():
    mids = [i for i, f in enumerate(FREQS) if 300 <= f <= 1000]
    for name, (directory, targets, df, extra) in RIGS.items():
        base = load(directory, df)
        curves = []
        for target in targets:
            points = load(directory, target)
            curve = [interp(points, min(f, LAST_FREQ)) - interp(base, min(f, LAST_FREQ))
                     for f in FREQS]
            level = sum(curve[i] for i in mids) / len(mids)
            curves.append([v - level for v in curve])
        centre = smooth([sum(vs) / len(vs) for vs in zip(*curves)])
        for side, sign in (("L", 1), ("R", -1)):  # L: upper edge, R: lower edge
            lines = []
            for f, c in zip(FREQS, centre):
                more = extra * min(1, max(0, math.log2(f / 3000)))
                lines.append(f"{f:.6f}\t{c + sign * (interp(TOLERANCE, f) + more):.3f}\n")
            (HERE / f"{name} {side}.txt").write_text("".join(lines))


if __name__ == "__main__":
    main()
