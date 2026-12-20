"""Supplementary orbit check. Run python orbits.py mixed_12_4 (or another stem)."""
import importlib
from collections import Counter
from itertools import combinations
import sys


def check(module, v, order):
    teams, permutations = module.action()
    g = {tuple(p) for p in permutations}
    points = list(range(v))
    groups = {frozenset(team) for team in teams}
    if sorted(x for team in teams for x in team) != points:
        raise ValueError('partition')
    if len(g) != order or any(sorted(p) != points for p in g):
        raise ValueError('permutations')
    if any(tuple(p[i] for i in q) not in g for p in g for q in g):
        raise ValueError('not closed')
    if any(frozenset(p[x] for x in team) not in groups for p in g for team in teams):
        raise ValueError('group partition not preserved')

    def orbit(xs):
        return {tuple(sorted(p[x] for x in xs)) for p in g}

    needed = set(combinations(points, 2))
    for team in teams:
        needed.difference_update(combinations(sorted(team), 2))
    pair_id = {}
    sizes = {}
    for pair in sorted(needed):
        if pair not in pair_id:
            pairs = orbit(pair)
            sizes[pair] = len(pairs)
            for e in pairs:
                pair_id[e] = pair

    seen = set()
    lengths = Counter()
    for b in module.BASES:
        length = len(orbit(b))
        lengths[length] += 1
        counts = Counter(pair_id[pair] for pair in combinations(sorted(b), 2))
        for rep, m in counts.items():
            if m * length != sizes[rep] or rep in seen:
                raise ValueError((b, rep))
            seen.add(rep)
    if seen != set(sizes):
        raise ValueError('uncovered orbit')
    print(f'PASS order {order}, pair orbits {len(seen)} {dict(Counter(sizes.values()))}, '
          f'block orbits {len(module.BASES)} {dict(lengths)}')


if __name__ == '__main__':
    params = {'mixed_12_4': (76, 24), 'mixed_5_8': (76, 12), 'mixed_11_5': (79, 21)}
    stem = sys.argv[1]
    v, order = params[stem]
    check(importlib.import_module(stem), v, order)
