"""Develop a 4-GDD of type 4^11 7^5 under an affine group of order 21.

On 0..62 write a label as 7*j+i. For r in Z/3 and h in Z/7 send i to
2^r*i+h mod 7 and apply (0 1 2)(4 5 6) to j exactly r times.
On 63..78 cycle the first three groups of four in order r steps, keeping
positions, and apply (76 77 78)^r to the fourth group. Point 75 is fixed.
"""
import json
from pathlib import Path
import sys


def action():
    teams = [[i+7*j for j in range(4)] for i in range(7)]
    teams += [list(range(i, i+4)) for i in range(63, 79, 4)]
    teams += [list(range(i, i+7)) for i in range(28, 63, 7)]
    perms = []
    layers = list(range(9))
    cycle = [1, 2, 0, 3, 5, 6, 4, 7, 8]
    for r in range(3):
        for h in range(7):
            perm = [7*j + (2**r*i+h) % 7 for j in layers for i in range(7)]
            perm += [63 + (i+4*r) % 12 for i in range(12)]
            perm += [75] + [76 + (i+r) % 3 for i in range(3)]
            perms.append(perm)
        layers = [cycle[j] for j in layers]
    return teams, perms


BASES = [
    (0, 3, 40, 53),
    (21, 29, 44, 50),
    (0, 2, 42, 62),
    (0, 1, 16, 33),
    (0, 24, 36, 57),
    (0, 9, 20, 54),
    (28, 35, 42, 75),
    (21, 22, 24, 55),
    (21, 49, 56, 75),
    (28, 41, 46, 57),
    (0, 8, 17, 75),
    (28, 36, 45, 62),
    (63, 69, 72, 75),
    (66, 70, 74, 75),
    (63, 67, 74, 76),
    (63, 68, 73, 77),
    (64, 68, 74, 78),
    (65, 69, 74, 77),
    (0, 46, 55, 72),
    (0, 30, 43, 68),
    (0, 27, 59, 64),
    (0, 13, 23, 70),
    (0, 31, 35, 74),
    (28, 55, 59, 66),
    (0, 25, 34, 77),
    (0, 22, 48, 71),
    (21, 28, 38, 69),
    (0, 39, 61, 63),
    (0, 11, 29, 73),
    (0, 28, 51, 67),
    (0, 52, 58, 65),
    (0, 45, 49, 78),
    (0, 38, 56, 76),
]


def construct():
    teams, perms = action()
    blocks = set()
    for base in BASES:
        orbit = {tuple(sorted(p[x] for x in base)) for p in perms}
        if blocks.intersection(orbit):
            raise ValueError('overlapping orbits')
        blocks.update(orbit)
    if len(blocks) != 485 or len(perms) != 21:
        raise ValueError('wrong development size')
    return {'teams': teams, 'blocks': [list(b) for b in sorted(blocks)]}


if __name__ == '__main__':
    design = construct()
    if len(sys.argv) == 1:
        print(json.dumps(design))
    elif len(sys.argv) == 2:
        if json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')) != design:
            raise SystemExit('schedule differs from the construction')
        print('MATCH 11 groups of four, 5 groups of seven, 485 blocks')
    else:
        raise SystemExit('supply a schedule file to compare, or no arguments to print')
