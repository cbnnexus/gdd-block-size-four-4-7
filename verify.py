"""Python 3.9+. Run python verify.py t s schedule.json [--test]."""
from itertools import combinations
from collections import Counter
import json
import random
import sys
from pathlib import Path


def require(cond, why):
    if not cond:
        raise ValueError(why)


def unique(items):
    require(len(dict(items)) == len(items), 'duplicate key')
    return dict(items)


def verify(text, t, s):
    data = json.loads(text, object_pairs_hook=unique)
    require(type(data) is dict and set(data) == {'teams', 'blocks'}, 'schema')
    v = 4*t + 7*s
    people = set(range(v))
    teams, blocks = data['teams'], data['blocks']
    for rows in (teams, blocks):
        require(type(rows) is list, 'rows')
        for row in rows:
            require(type(row) is list and all(type(x) is int and x in people for x in row), 'label')
            require(len(row) == len(set(row)), 'repeated label')
    require(sorted(map(len, teams)) == [4]*t + [7]*s, 'team sizes')
    require(Counter(x for team in teams for x in team) == Counter(people), 'partition')
    team_of = {x: i for i, team in enumerate(teams) for x in team}
    n = sum(len(g)*(v-len(g)) for g in teams)
    require(12*len(blocks) == n, 'block count')
    require(all(len(b) == 4 for b in blocks), 'block size')
    require(len(set(map(frozenset, blocks))) == len(blocks), 'duplicate block')
    deg = Counter(x for b in blocks for x in b)
    require(all(3*deg[x] == v-len(teams[team_of[x]]) for x in people), 'degree')
    counts = Counter(p for b in blocks for p in combinations(sorted(b), 2))
    missing = [{x} for x in range(v)]
    for x,y in combinations(range(v), 2):
        if counts[x,y] == 0:
            missing[x].add(y)
            missing[y].add(x)
        require(counts[x,y] == int(team_of[x] != team_of[y]), f'pair {(x,y)} occurs {counts[x,y]} times')
    recovered = set(map(frozenset, missing))
    require(recovered == set(map(frozenset, teams)), 'recovered teams')
    return f'PASS v={v} type=4^{t} 7^{s} blocks={len(blocks)} cross={len(counts)} within={v*(v-1)//2-len(counts)}'


def tests(text,t,s):
    def reject(obj, reason=None):
        try:
            verify(json.dumps(obj), t,s)
        except ValueError as e:
            if reason and not str(e).startswith(reason):
                raise
            return
        raise RuntimeError('accepted damaged copy')
    d = json.loads(text)
    b = d['blocks']
    reject(dict(d, blocks=b[1:]))
    reject(dict(d, blocks=b[:-1]+[b[0]]))
    reject(dict(d, blocks=[b[0][:3]]+b[1:]))
    reject(dict(d, blocks=[[True]+b[0][1:]]+b[1:]))
    reject(dict(d, blocks=[[b[0][1]]+b[0][1:]]+b[1:]))
    reject(dict(d, blocks=[[-1]+b[0][1:]]+b[1:]))
    g = d['teams']
    reject(dict(d, teams=[g[1]]+g[1:]))
    rng = random.Random(299)
    v = 4*t+7*s
    for _ in range(5):
        perm = rng.sample(range(v),v)
        obj = {k:[[perm[x] for x in rng.sample(r,len(r))] for r in rng.sample(rows,len(rows))]
               for k,rows in d.items()}
        verify(json.dumps(obj),t,s)
    team = {x:i for i,a in enumerate(g) for x in a}
    # Exchange players, keeping all degrees and four different teams per block.
    good = 0
    for a,c in combinations(b,2):
        if set(map(team.get,a)).isdisjoint(map(team.get,c)):
            a[0],c[0] = c[0],a[0]
            reject(d, 'pair ')
            a[0],c[0] = c[0],a[0]
            good += 1
            if good == 10:
                break
    require(good == 10, 'not enough swaps')
    print('PASS 5 relabelings, 7 malformed designs and 10 degree-preserving swaps')


if __name__ == '__main__':
    t,s = map(int,sys.argv[1:3])
    text = Path(sys.argv[3]).read_text(encoding='utf-8')
    print(verify(text,t,s))
    if sys.argv[4:] == ['--test']:
        tests(text,t,s)
