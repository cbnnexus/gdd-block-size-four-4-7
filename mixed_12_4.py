"""Develop a 4-GDD of type 4^12 7^4 under SL(2,3).

Order the determinant-one matrices over F_3 with the identity first and
the rest lexicographically by rows. Use three copies and the four lines
through the origin. A group of four is {M,-M} in the first two copies.
A group of seven is a line L together with the six matrices in the third
copy sending the first coordinate axis to L. Act by left multiplication.
"""
from itertools import product
import json
from pathlib import Path
import sys


def action():
    identity = (1, 0, 0, 1)
    matrices = [identity]
    for m in product(range(3), repeat=4):
        a, b, c, d = m
        if m != identity and (a*d - b*c) % 3 == 1:
            matrices.append(m)
    lines = [(1, 0), (1, 1), (1, 2), (0, 1)]

    def multiply(m, n):
        a, b, c, d = m
        e, f, g, h = n
        return tuple(x % 3 for x in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))

    def image(m, i):
        a, b, c, d = m
        x, y = lines[i]
        u, v = (a*x+b*y) % 3, (c*x+d*y) % 3
        # Normalize to (1,v/u) when possible. Each nonzero element is its own inverse.
        return (v*u) % 3 if u else 3

    teams = []
    perms = []
    for i, m in enumerate(matrices):
        j = matrices.index(tuple((-x) % 3 for x in m))
        if i < j:
            teams.append([i, j, i+24, j+24])
        left = [matrices.index(multiply(m, n)) for n in matrices]
        perm = [offset+x for offset in (0, 24, 48) for x in left]
        perms.append(perm + [72+image(m, k) for k in range(4)])
    for k in range(4):
        teams.append([48+i for i,m in enumerate(matrices) if image(m, 0) == k] + [72+k])
    return teams, perms


BASES = [
    (72, 73, 74, 75),
    (0, 3, 22, 73),
    (0, 6, 20, 74),
    (24, 33, 49, 73),
    (0, 33, 56, 72),
    (0, 35, 48, 75),
    (0, 29, 38, 65),
    (0, 9, 40, 41),
    (24, 29, 51, 68),
    (24, 25, 66, 70),
    (0, 25, 43, 58),
    (0, 28, 44, 70),
    (0, 26, 32, 37),
    (0, 36, 45, 60),
    (0, 46, 52, 64),
    (0, 42, 55, 63),
    (0, 5, 21, 47),
    (0, 10, 49, 69),
    (0, 16, 54, 71),
    (0, 1, 8, 66),
    (0, 53, 57, 67),
]


def construct():
    teams, perms = action()
    blocks = set()
    for base in BASES:
        orbit = {tuple(sorted(p[x] for x in base)) for p in perms}
        if blocks.intersection(orbit):
            raise ValueError('overlapping orbits')
        blocks.update(orbit)
    if len(blocks) != 449 or len(perms) != 24:
        raise ValueError('wrong development size')
    return {'teams': teams, 'blocks': [list(b) for b in sorted(blocks)]}


if __name__ == '__main__':
    design = construct()
    if len(sys.argv) == 1:
        print(json.dumps(design))
    elif len(sys.argv) == 2:
        if json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')) != design:
            raise SystemExit('schedule differs from the construction')
        print('MATCH 12 groups of four, 4 groups of seven, 449 blocks')
    else:
        raise SystemExit('supply a schedule file to compare, or no arguments to print')
