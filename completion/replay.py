"""Replay the eleven schedules. An optional earlier directory adds three more.
Usage: python replay.py [--earlier DIRECTORY] [--test]
"""
import argparse
import hashlib
import json
from pathlib import Path

import develop
import mixed_11_8
import mixed_20_5
import verify

# Theorem 4.1, ordered by point count. Triples are v, t, s.
CASES = [
    (76,12,4), (76,5,8), (79,11,5),
    (100,11,8), (103,17,5), (103,10,9), (103,3,13),
    (115,20,5), (124,3,16), (127,9,13), (127,2,17),
    (139,19,9), (139,12,13), (139,5,17),
]
# Commit 885138ddd144483f93d9c6fa9fdadbfe36d9d053
EARLIER = {
    (12,4): 'cf65ece7c50f868810c54ab2b9cf6b447d7647c5ac407a7d0dcbe35f54ced3f9',
    (5,8): '285058169b187d45100dce9f4e4a4888784ccbc0a0936c74d6dcc5f0f9e65633',
    (11,5): '9d209f39ec51032691ded59c6fd42eb6ddaf3b8e8593c653b4fc4699c706bd57',
}

def regenerate(t, s):
    if (t,s) == (11,8):
        return mixed_11_8.construct()
    if (t,s) == (20,5):
        return mixed_20_5.construct()
    return develop.construct(t,s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--earlier', type=Path)
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    path = Path(__file__).with_name('schedules.json')
    data = json.loads(path.read_text(), object_pairs_hook=verify.unique)
    expected = {f'mixed_{t}_{s}' for v,t,s in CASES if (t,s) not in EARLIER}
    verify.require(len(set(CASES)) == 14 and len(expected) == 11, 'case list')
    verify.require(set(data) == expected, 'wrong list of schedules')
    total = pairs = blocks = 0
    for v,t,s in CASES:
        verify.require(v == 4*t+7*s and max(t,s) >= 4 and min(t,s) >= 0
                       and (t+s)%3 == 1 and s%4 in (0,1), 'hypotheses')
        stem = f'mixed_{t}_{s}'
        if (t,s) in EARLIER:
            if not args.earlier:
                continue
            raw = (args.earlier / (stem+'.json')).read_bytes()
            verify.require(hashlib.sha256(raw).hexdigest() == EARLIER[t,s], stem+' hash')
            text = raw.decode('utf-8')
        else:
            text = json.dumps(data[stem])
            verify.require(data[stem] == regenerate(t,s), stem+' regeneration')
        print(verify.verify(text,t,s))
        if args.test:
            verify.tests(text,t,s)
        total += 1
        pairs += v*(v-1)//2
        blocks += len(json.loads(text)['blocks'])
    print(f'PASS {total} designs, {blocks} blocks, {pairs} unordered pairs')

if __name__ == '__main__':
    main()

