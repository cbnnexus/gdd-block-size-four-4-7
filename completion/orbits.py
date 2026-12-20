"""Supplementary orbit check. Run python orbits.py."""
from types import SimpleNamespace
import develop
import mixed_11_8
import mixed_20_5
from collections import Counter
from itertools import combinations


def check(module, v, order, stop=None):
    teams, permutations = module.action()
    g = {tuple(p) for p in permutations}
    points = list(range(v))
    groups = {frozenset(team) for team in teams}
    if stop is not None and any(set(p[:stop]) != set(range(stop)) for p in g):
        raise ValueError('small set not preserved')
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
    if stop is not None:
        needed.difference_update(combinations(range(stop,v),2))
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


def part(teams, perms, bases):
    return SimpleNamespace(action=lambda: (teams, perms), BASES=bases)


if __name__ == '__main__':
    print('100 points')
    check(mixed_11_8, 100, 21)
    print('115 points')
    check(part(*mixed_20_5.outer(), mixed_20_5.OUTER), 115, 21)
    check(part(*mixed_20_5.inner(), mixed_20_5.INNER), 31, 6)
    for size,(n,cycles,bases) in develop.FILL.items():
        print('Small set', size)
        teams = [list(range(i,4*n,n)) for i in range(n)]
        if 4*n < size:
            teams.append(list(range(4*n,size)))
        check(part(teams, develop.cyclic_perms(cycles), bases), size, n)
    for (t,s),(order,f,batches,tail,bases) in develop.OUTER.items():
        print('Outer', t, s)
        stop = f*order+6*sum(batches)
        teams = develop.construct(t,s)['teams']
        teams = [g for g in teams if min(g)<stop]
        unused = set(range(4*t+7*s)).difference(x for g in teams for x in g)
        teams.append(sorted(unused))
        if (t,s) == (3,13):
            _, perms = develop.product_action()
        else:
            perms = develop.cyclic_perms([order]*(stop//order)+batches+tail)
        check(part(teams, perms, bases), 4*t+7*s, order, stop)
