"""A 4-GDD of type 4^11 7^8 on labels 0 through 99.
Write each label below 84 as 7*j+i. Act on i by i -> 2^r*i+h mod 7
while cycling layers by (0 1 2)(4 5 6)(7 8 9) raised to r.
Shift 84..95 by 4*r modulo 12, fix 96, shift 97..99 by r modulo 3.
"""
from pathlib import Path
import json
import sys

def action():
    teams = [[i+7*j for j in range(4)] for i in range(7)]
    teams += [list(range(i,i+7)) for i in range(28,84,7)]
    teams += [list(range(i,i+4)) for i in range(84,100,4)]
    perms = []
    cycle = [1,2,0,3,5,6,4,8,9,7,10,11]
    layers = list(range(12))
    for r in range(3):
        for h in range(7):
            p = [7*j+(2**r*i+h)%7 for j in layers for i in range(7)]
            p += [84+(i+4*r)%12 for i in range(12)]
            p += [96]+[97+(i+r)%3 for i in range(3)]
            perms.append(p)
        layers = [cycle[j] for j in layers]
    return teams, perms

BASES = [
    (21, 70, 77, 96),
    (85, 88, 94, 96),
    (87, 91, 95, 96),
    (85, 89, 95, 98),
    (84, 89, 94, 97),
    (87, 90, 94, 98),
    (84, 88, 95, 99),
    (21, 32, 36, 44),
    (0, 37, 60, 96),
    (0, 24, 25, 46),
    (0, 27, 75, 84),
    (28, 36, 79, 84),
    (0, 49, 58, 92),
    (0, 33, 59, 88),
    (21, 34, 57, 97),
    (21, 54, 71, 81),
    (21, 31, 55, 80),
    (0, 23, 28, 93),
    (21, 50, 60, 68),
    (0, 22, 30, 90),
    (0, 26, 68, 87),
    (0, 8, 62, 89),
    (28, 65, 83, 89),
    (28, 69, 72, 85),
    (0, 52, 66, 97),
    (0, 31, 81, 99),
    (0, 34, 73, 98),
    (0, 50, 78, 86),
    (0, 11, 51, 77),
    (49, 70, 79, 95),
    (0, 3, 35, 83),
    (0, 32, 67, 79),
    (28, 38, 54, 59),
    (28, 55, 56, 94),
    (0, 1, 13, 64),
    (0, 44, 53, 72),
    (28, 40, 66, 95),
    (0, 36, 48, 61),
    (28, 37, 67, 71),
    (0, 9, 65, 74),
    (0, 10, 43, 95),
    (0, 29, 54, 70),
    (0, 2, 40, 47),
    (0, 42, 76, 94),

]

def construct():
    teams, perms = action()
    blocks = set()
    for b in BASES:
        orbit = {tuple(sorted(p[x] for x in b)) for p in perms}
        if blocks & orbit:
            raise ValueError('overlapping orbits')
        blocks.update(orbit)
    return dict(teams=teams, blocks=[list(b) for b in sorted(blocks)])

if __name__ == '__main__':
    design = construct()
    if len(sys.argv) == 1:
        print(json.dumps(design))
    elif len(sys.argv) == 2 and json.loads(Path(sys.argv[1]).read_text()) == design:
        print('MATCH', len(BASES), 'bases', len(design['blocks']), 'blocks')
    else:
        raise SystemExit('expected a matching schedule or no arguments')
