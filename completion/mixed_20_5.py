"""Generate the two parts of an index-one 4-GDD of type 4^20 7^5.

First act on 0..114 with one group of size 31 on 84..114.
Then develop a separate design on that group, using local labels 0..30.
"""
from pathlib import Path
import json
import sys

def outer():
    teams = [[a+i+7*j for j in range(4)] for a in (0,28) for i in range(7)]
    teams += [list(range(a,a+7)) for a in range(56,84,7)]
    teams.append(list(range(84,115)))
    perms = []
    for r in range(3):
        for h in range(7):
            p = []
            for j in range(12):
                layer = j if j%4 == 3 else j//4*4+(j%4+r)%3
                p.extend(7*layer+(2**r*i+h)%7 for i in range(7))
            p += [a+(i+r)%3 for a in range(84,114,3) for i in range(3)]
            perms.append(p+[114])
    return teams, perms

def inner():
    teams = [list(range(i,24,6)) for i in range(6)]+[list(range(24,31))]
    perms = []
    for h in range(6):
        p = [a+(i+h)%6 for a in range(0,24,6) for i in range(6)]
        p += [a+(i+h)%3 for a in (24,27) for i in range(3)]
        perms.append(p+[30])
    return teams, perms

OUTER = [
    (21, 49, 77, 114),
    (28, 41, 46, 78),
    (21, 22, 26, 79),
    (0, 1, 5, 20),
    (28, 29, 31, 61),
    (49, 50, 59, 64),
    (21, 30, 70, 83),
    (0, 10, 32, 63),
    (0, 34, 71, 114),
    (0, 50, 56, 90),
    (28, 68, 83, 92),
    (0, 35, 45, 92),
    (0, 27, 73, 91),
    (0, 52, 81, 112),
    (0, 24, 48, 113),
    (28, 56, 73, 112),
    (0, 39, 62, 111),
    (21, 60, 76, 106),
    (0, 76, 77, 107),
    (0, 8, 51, 106),
    (28, 36, 47, 105),
    (0, 69, 78, 96),
    (0, 38, 55, 97),
    (0, 41, 64, 98),
    (21, 29, 71, 98),
    (0, 42, 83, 104),
    (21, 28, 59, 104),
    (28, 52, 69, 103),
    (0, 13, 59, 103),
    (0, 22, 33, 95),
    (28, 53, 77, 93),
    (0, 47, 61, 93),
    (0, 60, 74, 94),
    (0, 37, 49, 85),
    (21, 31, 53, 89),
    (0, 23, 54, 101),
    (28, 51, 67, 109),
    (0, 25, 65, 84),
    (0, 26, 36, 108),
    (0, 75, 80, 109),
    (0, 43, 67, 110),
    (0, 28, 44, 100),
    (0, 40, 79, 89),
    (28, 62, 64, 85),
    (0, 30, 82, 86),
    (0, 57, 68, 88),
    (0, 29, 66, 87),
    (0, 31, 70, 99),
    (56, 69, 83, 99),
]

INNER = [
    (0, 3, 19, 22),
    (6, 9, 13, 16),
    (18, 20, 22, 30),
    (0, 11, 14, 30),
    (12, 13, 23, 26),
    (12, 14, 21, 27),
    (0, 10, 15, 23),
    (0, 2, 13, 25),
    (0, 8, 16, 27),
    (0, 1, 21, 29),
    (0, 7, 9, 24),
    (6, 7, 23, 27),
    (6, 20, 21, 25),
]

def develop(perms, bases, offset):
    result = set()
    for b in bases:
        orbit = {tuple(sorted(offset+p[x] for x in b)) for p in perms}
        if result & orbit:
            raise ValueError('overlapping orbits')
        result.update(orbit)
    return sorted(result)

def construct():
    groups, p = outer()
    fill, q = inner()
    teams = groups[:-1]+[[84+x for x in g] for g in fill]
    blocks = develop(p, OUTER, 0)+develop(q, INNER, 84)
    return dict(teams=teams, blocks=[list(b) for b in sorted(blocks)])

if __name__ == '__main__':
    design = construct()
    if len(sys.argv) == 1:
        print(json.dumps(design))
    elif len(sys.argv) == 2 and json.loads(Path(sys.argv[1]).read_text()) == design:
        print('MATCH', len(OUTER)+len(INNER), 'bases', len(design['blocks']), 'blocks')
    else:
        raise SystemExit('expected a matching schedule or no arguments')
