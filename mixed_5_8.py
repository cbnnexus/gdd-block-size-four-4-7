"""Develop a 4-GDD of type 4^5 7^8 under a cyclic group of order 12.

Split the labels, in order, into cycles of lengths 12,12,12,12,12,6,2,6,2.
Advance all nine cycles by the same number of steps. The first cycle
contains three groups of four and the last two contain two more.
Cycles two to four together with cycle six contain six groups of seven.
Cycles five and seven contain the other two.
"""
import json
from pathlib import Path
import sys


def action():
    teams = [list(range(i, 12, 3)) for i in range(3)]
    teams += [list(range(68+i, 76, 2)) for i in range(2)]
    teams += [list(range(12+i, 48, 6)) + [60+i] for i in range(6)]
    teams += [list(range(48+i, 60, 2)) + [66+i] for i in range(2)]
    perms = []
    for h in range(12):
        perm = []
        for length in (12, 12, 12, 12, 12, 6, 2, 6, 2):
            start = len(perm)
            perm.extend(start + (i+h) % length for i in range(length))
        perms.append(perm)
    return teams, perms


BASES = [
    (66, 67, 74, 75),
    (0, 4, 8, 74),
    (60, 63, 69, 72),
    (60, 61, 71, 74),
    (60, 67, 68, 73),
    (60, 62, 64, 66),
    (0, 13, 47, 66),
    (12, 25, 44, 66),
    (0, 29, 56, 67),
    (24, 41, 53, 75),
    (12, 26, 57, 74),
    (0, 18, 46, 75),
    (0, 15, 26, 64),
    (0, 30, 32, 63),
    (12, 29, 51, 63),
    (0, 25, 39, 60),
    (12, 13, 55, 65),
    (12, 39, 53, 62),
    (0, 37, 48, 65),
    (0, 5, 36, 61),
    (36, 49, 54, 62),
    (12, 33, 43, 70),
    (24, 37, 47, 57),
    (0, 12, 38, 45),
    (36, 37, 45, 52),
    (12, 16, 41, 71),
    (24, 25, 40, 69),
    (12, 27, 47, 52),
    (0, 2, 42, 70),
    (0, 41, 50, 73),
    (0, 35, 44, 69),
    (0, 34, 54, 57),
    (0, 24, 28, 31),
    (0, 17, 33, 51),
    (12, 32, 56, 68),
    (12, 34, 48, 69),
    (0, 20, 27, 55),
    (0, 1, 22, 59),
    (0, 23, 49, 71),
    (0, 14, 16, 19),
    (0, 52, 53, 72),
]


def construct():
    teams, perms = action()
    blocks = set()
    for base in BASES:
        orbit = {tuple(sorted(p[x] for x in base)) for p in perms}
        if blocks.intersection(orbit):
            raise ValueError('overlapping orbits')
        blocks.update(orbit)
    if len(blocks) != 442 or len(perms) != 12:
        raise ValueError('wrong development size')
    return {'teams': teams, 'blocks': [list(b) for b in sorted(blocks)]}


if __name__ == '__main__':
    design = construct()
    if len(sys.argv) == 1:
        print(json.dumps(design))
    elif len(sys.argv) == 2:
        if json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')) != design:
            raise SystemExit('schedule differs from the construction')
        print('MATCH 5 groups of four, 8 groups of seven, 442 blocks')
    else:
        raise SystemExit('supply a schedule file to compare, or no arguments to print')
