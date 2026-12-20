#!/usr/bin/env python3
"""Independent verifier for 4-GDDs of type 4^t 7^s (Project #93).

Written strictly from the mathematical definition of an index-one 4-GDD
(Abel, Britz, Bunjamin, Combe, J. Combin. Des. 32 (2024), 328-346;
arXiv:2309.12823v4) without importing or reusing any code from the finder.

Capabilities:
  1. Direct pair-by-pair verification from the definition on all 11 new
     schedules in schedules.json and (optionally) the 3 pinned earlier
     schedules from commit 885138ddd144483f93d9c6fa9fdadbfe36d9d053.
  2. Recovery of the group partition purely from the missing-pairs graph
     (complement of covered pairs must be a disjoint union of cliques
     matching the declared teams and type 4^t 7^s).
  3. Exact degree and neighborhood triple-partition checks for every point.
  4. Independent AST-only extraction of base-block tables from mixed_11_8.py,
     mixed_20_5.py, and develop.py, regenerating every schedule from the
     mathematical descriptions in THEOREM.md and verifying exact match.
  5. Finite-group axioms (bijectivity, exact order, identity, composition
     closure, inversion, partition preservation) and pair-orbit exact-cover
     checks for every construction component.
  6. Adversarial mutation tests per design: random relabelings (must pass),
     structural corruptions, degree-preserving 2-block and 3-block swaps,
     and team-and-degree-preserving 2-block swaps (all must fail).
  7. Arithmetic verification of Theorem 4.1 hypotheses, exception list,
     and every summary table entry in THEOREM.md.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import itertools
import json
import math
import random
import re
import sys
import urllib.request
from collections import Counter, deque
from pathlib import Path
from typing import Any


PINNED_COMMIT = "885138ddd144483f93d9c6fa9fdadbfe36d9d053"
PINNED_RAW_BASE = (
    f"https://raw.githubusercontent.com/cbnnexus/gdd-block-size-four-4-7/{PINNED_COMMIT}"
)

# Exact 14 possible exceptions listed in Theorem 4.1 (arXiv:2309.12823v4, p. 14)
# and Lemma 3.8 / Tables 1-2 (pp. 8-10).
THEOREM_4_1_EXCEPTIONS: list[tuple[int, int, int]] = [
    (76, 12, 4),
    (76, 5, 8),
    (79, 11, 5),
    (100, 11, 8),
    (103, 17, 5),
    (103, 10, 9),
    (103, 3, 13),
    (115, 20, 5),
    (124, 3, 16),
    (127, 9, 13),
    (127, 2, 17),
    (139, 19, 9),
    (139, 12, 13),
    (139, 5, 17),
]

EARLIER_CASES: dict[tuple[int, int], tuple[int, str]] = {
    (12, 4): (449, "cf65ece7c50f868810c54ab2b9cf6b447d7647c5ac407a7d0dcbe35f54ced3f9"),
    (5, 8): (442, "285058169b187d45100dce9f4e4a4888784ccbc0a0936c74d6dcc5f0f9e65633"),
    (11, 5): (485, "9d209f39ec51032691ded59c6fd42eb6ddaf3b8e8593c653b4fc4699c706bd57"),
}

# Expected table figures from THEOREM.md for the 11 new cases:
# (t, s): (v, deg4, deg7, blocks, covered_pairs, absent_pairs)
NEW_CASE_SPECS: dict[tuple[int, int], tuple[int, int, int, int, int, int]] = {
    (11, 8): (100, 32, 31, 786, 4716, 234),
    (17, 5): (103, 33, 32, 841, 5046, 207),
    (10, 9): (103, 33, 32, 834, 5004, 249),
    (3, 13): (103, 33, 32, 827, 4962, 291),
    (20, 5): (115, 37, 36, 1055, 6330, 225),
    (3, 16): (124, 40, 39, 1212, 7272, 354),
    (9, 13): (127, 41, 40, 1279, 7674, 327),
    (2, 17): (127, 41, 40, 1272, 7632, 369),
    (19, 9): (139, 45, 44, 1548, 9288, 303),
    (12, 13): (139, 45, 44, 1541, 9246, 345),
    (5, 17): (139, 45, 44, 1534, 9204, 387),
}

# Expected exact two-part decomposition stats for the 9 develop.py cases:
# (t, s): (order, outer_bases, h, m, outer_blocks, inner_blocks_incl_splits)
DEVELOP_TABLE_SPECS: dict[tuple[int, int], tuple[int, int, int, int, int, int]] = {
    (17, 5): (12, 67, 31, 4, 772, 69),
    (10, 9): (12, 65, 31, 8, 764, 70),
    (3, 13): (18, 48, 31, 12, 756, 71),
    (3, 16): (24, 48, 28, 16, 1152, 60),
    (9, 13): (24, 51, 31, 12, 1208, 71),
    (2, 17): (24, 50, 31, 16, 1200, 72),
    (19, 9): (24, 60, 43, 8, 1408, 140),
    (12, 13): (24, 59, 43, 12, 1400, 141),
    (5, 17): (24, 58, 43, 16, 1392, 142),
}


class VerificationError(Exception):
    """Raised when a design, construction, or invariant fails verification."""


def is_exact_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def strict_json_loads(text: str) -> Any:
    def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for k, v in pairs:
            if k in obj:
                raise VerificationError(f"Duplicate JSON key: {k!r}")
            obj[k] = v
        return obj

    return json.loads(text, object_pairs_hook=reject_duplicate_keys)


def verify_gdd_from_definition(
    teams: Any,
    blocks: Any,
    t: int,
    s: int,
) -> dict[str, int]:
    """Verify an index-one 4-GDD of type 4^t 7^s strictly from the definition.

    Checks:
      1. Exact partition of {0, ..., v-1} into t groups of size 4 and s groups of size 7.
      2. Distinct legal 4-element subsets as blocks.
      3. Full pair-incidence counts: 1 for every cross-group pair, 0 for every within-group pair.
      4. Point degrees equal to (v - g)/3 and exact neighborhood partition into triples.
      5. Independent recovery of groups as connected components / cliques of the missing-pairs graph.
    """
    v = 4 * t + 7 * s
    if not isinstance(teams, list) or not isinstance(blocks, list):
        raise VerificationError("teams and blocks must be lists")

    # 1. Partition & group size checks
    point_to_group: dict[int, int] = {}
    group_sets: list[frozenset[int]] = []
    size_counts: Counter[int] = Counter()

    for gid, grp in enumerate(teams):
        if not isinstance(grp, list) or not grp:
            raise VerificationError(f"Group {gid} is not a nonempty list")
        seen_in_grp: set[int] = set()
        for pt in grp:
            if not is_exact_int(pt) or not (0 <= pt < v):
                raise VerificationError(f"Invalid point {pt!r} in group {gid}")
            if pt in seen_in_grp:
                raise VerificationError(f"Duplicate point {pt} inside group {gid}")
            if pt in point_to_group:
                raise VerificationError(f"Point {pt} appears in multiple groups")
            seen_in_grp.add(pt)
            point_to_group[pt] = gid
        size_counts[len(seen_in_grp)] += 1
        group_sets.append(frozenset(seen_in_grp))

    if len(point_to_group) != v:
        raise VerificationError(f"Partition covers {len(point_to_group)} points, expected {v}")

    expected_sizes: Counter[int] = Counter()
    if t > 0:
        expected_sizes[4] = t
    if s > 0:
        expected_sizes[7] = s
    if size_counts != expected_sizes:
        raise VerificationError(f"Group size multiset {dict(size_counts)} != {dict(expected_sizes)}")

    # 2. Block legality & distinctness + 3. Full pair counting + 4. Neighborhood tracking
    seen_blocks: set[frozenset[int]] = set()
    pair_counts = [[0] * v for _ in range(v)]
    degrees = [0] * v
    neighbors: list[list[tuple[int, int, int]]] = [[] for _ in range(v)]

    for bidx, blk in enumerate(blocks):
        if not isinstance(blk, list) or len(blk) != 4:
            raise VerificationError(f"Block {bidx} is not a 4-element list: {blk!r}")
        for pt in blk:
            if not is_exact_int(pt) or not (0 <= pt < v):
                raise VerificationError(f"Block {bidx} has invalid point {pt!r}")
        bset = frozenset(blk)
        if len(bset) != 4:
            raise VerificationError(f"Block {bidx} has repeated points: {blk!r}")
        if bset in seen_blocks:
            raise VerificationError(f"Duplicate block detected: {sorted(bset)}")
        seen_blocks.add(bset)

        pts = sorted(bset)
        for p in pts:
            degrees[p] += 1
            others = tuple(q for q in pts if q != p)
            neighbors[p].append(others)
        for i in range(4):
            a = pts[i]
            for j in range(i + 1, 4):
                b = pts[j]
                pair_counts[a][b] += 1
                pair_counts[b][a] += 1

    # 3. Exhaustive unordered-pair check across all v*(v-1)/2 pairs
    covered_pairs = 0
    absent_pairs = 0
    missing_adj: list[set[int]] = [set() for _ in range(v)]

    for a in range(v):
        ga = point_to_group[a]
        for b in range(a + 1, v):
            gb = point_to_group[b]
            c = pair_counts[a][b]
            if ga == gb:
                if c != 0:
                    raise VerificationError(
                        f"Intra-group pair ({a},{b}) in group {ga} occurs {c} times (expected 0)"
                    )
                absent_pairs += 1
                missing_adj[a].add(b)
                missing_adj[b].add(a)
            else:
                if c != 1:
                    raise VerificationError(
                        f"Cross-group pair ({a},{b}) occurs {c} times (expected 1)"
                    )
                covered_pairs += 1

    expected_absent = 6 * t + 21 * s
    expected_total_pairs = v * (v - 1) // 2
    expected_covered = expected_total_pairs - expected_absent
    if expected_covered % 6 != 0:
        raise VerificationError("Parameters fail divisibility by 6")
    expected_blocks = expected_covered // 6

    if absent_pairs != expected_absent:
        raise VerificationError(f"Absent pairs {absent_pairs} != {expected_absent}")
    if covered_pairs != expected_covered:
        raise VerificationError(f"Covered pairs {covered_pairs} != {expected_covered}")
    if len(blocks) != expected_blocks:
        raise VerificationError(f"Block count {len(blocks)} != {expected_blocks}")

    # 4. Degrees and neighborhood triple-partition check
    all_pts = set(range(v))
    for p in range(v):
        grp = group_sets[point_to_group[p]]
        gsize = len(grp)
        if (v - gsize) % 3 != 0:
            raise VerificationError(f"Degree not integral for point {p} in group size {gsize}")
        expected_deg = (v - gsize) // 3
        if degrees[p] != expected_deg:
            raise VerificationError(
                f"Point {p} has degree {degrees[p]}, expected {expected_deg}"
            )
        seen_nb: set[int] = set()
        for triple in neighbors[p]:
            for q in triple:
                if q in seen_nb:
                    raise VerificationError(f"Point {q} repeated in neighborhood of {p}")
                seen_nb.add(q)
        if seen_nb != all_pts - grp:
            raise VerificationError(f"Neighborhood of {p} does not partition V \\ G(p)")

    # 5. Independent recovery of teams from the missing-pairs graph (ignoring declared teams)
    # Build missing graph strictly from pair_counts == 0
    pure_missing_adj: list[set[int]] = [set() for _ in range(v)]
    for a in range(v):
        for b in range(a + 1, v):
            if pair_counts[a][b] == 0:
                pure_missing_adj[a].add(b)
                pure_missing_adj[b].add(a)

    visited = [False] * v
    recovered_groups: set[frozenset[int]] = set()
    for start in range(v):
        if visited[start]:
            continue
        comp: set[int] = set()
        q = deque([start])
        visited[start] = True
        while q:
            u = q.popleft()
            comp.add(u)
            for w in pure_missing_adj[u]:
                if not visited[w]:
                    visited[w] = True
                    q.append(w)
        # Verify component is a clique in the missing-pairs graph
        for u in comp:
            if pure_missing_adj[u] != comp - {u}:
                raise VerificationError(
                    f"Missing-pairs component {sorted(comp)} is not a clique at vertex {u}"
                )
        recovered_groups.add(frozenset(comp))

    if recovered_groups != set(group_sets):
        raise VerificationError("Groups recovered from missing pairs do not match declared teams")

    return {
        "v": v,
        "blocks": len(blocks),
        "covered_pairs": covered_pairs,
        "absent_pairs": absent_pairs,
        "total_pairs": expected_total_pairs,
    }


def _eval_safe_ast(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Tuple):
        return tuple(_eval_safe_ast(e) for e in node.elts)
    if isinstance(node, ast.List):
        return [_eval_safe_ast(e) for e in node.elts]
    if isinstance(node, ast.Dict):
        return {_eval_safe_ast(k): _eval_safe_ast(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        left = _eval_safe_ast(node.left)
        right = _eval_safe_ast(node.right)
        if isinstance(left, list) and is_exact_int(right):
            return left * right
    raise VerificationError(f"Unsupported AST node in constant table: {ast.dump(node)}")


def extract_python_constant(path: Path, name: str) -> Any:
    """Safely extract a top-level constant table from a Python file via AST."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return _eval_safe_ast(node.value)
    raise VerificationError(f"Constant {name!r} not found in {path}")


def check_finite_group_and_orbits(
    name: str,
    v: int,
    perms: list[list[int]],
    expected_order: int,
    partition: list[list[int]],
    bases: list[tuple[int, int, int, int]],
    hole_start: int | None = None,
) -> tuple[list[tuple[int, int, int, int]], Counter[int]]:
    """Independently check group axioms, partition preservation, and pair-orbit exact cover."""
    pts = list(range(v))
    perm_tuples = [tuple(p) for p in perms]
    perm_set = set(perm_tuples)

    if len(perm_set) != expected_order:
        raise VerificationError(
            f"{name}: group size {len(perm_set)} != expected {expected_order}"
        )
    identity = tuple(pts)
    if identity not in perm_set:
        raise VerificationError(f"{name}: identity permutation missing")

    # Bijectivity and inverses
    for p in perm_set:
        if len(p) != v or sorted(p) != pts:
            raise VerificationError(f"{name}: map is not a bijection on 0..{v-1}")
        inv = [0] * v
        for idx, img in enumerate(p):
            inv[img] = idx
        if tuple(inv) not in perm_set:
            raise VerificationError(f"{name}: missing inverse for permutation")

    # Composition closure
    for p in perm_set:
        for q in perm_set:
            comp = tuple(p[q[i]] for i in range(v))
            if comp not in perm_set:
                raise VerificationError(f"{name}: permutation set is not closed under composition")

    # Partition preservation (and hole preservation if two-part)
    if sorted(x for grp in partition for x in grp) != pts:
        raise VerificationError(f"{name}: partition does not cover 0..{v-1}")
    group_fsets = {frozenset(grp) for grp in partition}
    for p in perm_set:
        for grp in group_fsets:
            if frozenset(p[x] for x in grp) not in group_fsets:
                raise VerificationError(f"{name}: permutation does not preserve partition")
        if hole_start is not None:
            hole = set(range(hole_start, v))
            if {p[x] for x in hole} != hole:
                raise VerificationError(f"{name}: permutation does not preserve hole H")

    # Build required unordered pairs
    required_pairs: set[tuple[int, int]] = set()
    pt_gid = {x: gid for gid, grp in enumerate(partition) for x in grp}
    for a in range(v):
        for b in range(a + 1, v):
            if pt_gid[a] == pt_gid[b]:
                continue
            if hole_start is not None and a >= hole_start and b >= hole_start:
                continue
            required_pairs.add((a, b))

    # Partition required pairs into G-orbits
    pair_to_rep: dict[tuple[int, int], tuple[int, int]] = {}
    orbit_size: dict[tuple[int, int], int] = {}
    for e in sorted(required_pairs):
        if e in pair_to_rep:
            continue
        orb = {tuple(sorted((p[e[0]], p[e[1]]))) for p in perm_set}
        if not orb.issubset(required_pairs):
            raise VerificationError(f"{name}: pair orbit escapes required pairs")
        rep = min(orb)
        orbit_size[rep] = len(orb)
        for pair in orb:
            pair_to_rep[pair] = rep

    # Develop base blocks and check exact orbit coverage
    all_blocks: set[tuple[int, int, int, int]] = set()
    block_orbit_lengths: Counter[int] = Counter()
    covered_orbits: set[tuple[int, int]] = set()

    for b in bases:
        if len(set(b)) != 4:
            raise VerificationError(f"{name}: base block {b} does not have 4 distinct points")
        if hole_start is not None:
            in_hole = sum(1 for x in b if x >= hole_start)
            if in_hole > 1:
                raise VerificationError(
                    f"{name}: outer base block {b} has {in_hole} > 1 points in H"
                )
        borb = {tuple(sorted(p[x] for x in b)) for p in perm_set}
        if all_blocks & borb:
            raise VerificationError(f"{name}: overlapping block orbits at base {b}")
        L = len(borb)
        if expected_order % L != 0:
            raise VerificationError(f"{name}: orbit length {L} does not divide |G|={expected_order}")
        block_orbit_lengths[L] += 1
        all_blocks.update(borb)

        # Pair orbit multiplicity check: q * L == |P| and each required orbit hit once
        q_counts: Counter[tuple[int, int]] = Counter()
        for x, y in itertools.combinations(sorted(b), 2):
            if (x, y) not in pair_to_rep:
                raise VerificationError(f"{name}: base block {b} contains forbidden pair {(x,y)}")
            q_counts[pair_to_rep[(x, y)]] += 1
        for rep, q in q_counts.items():
            if q * L != orbit_size[rep]:
                raise VerificationError(
                    f"{name}: base {b} gives q*L={q}*{L} != |P|={orbit_size[rep]} on {rep}"
                )
            if rep in covered_orbits:
                raise VerificationError(f"{name}: pair orbit {rep} covered by multiple bases")
            covered_orbits.add(rep)

    if covered_orbits != set(orbit_size):
        missing = len(set(orbit_size) - covered_orbits)
        raise VerificationError(f"{name}: {missing} required pair orbits uncovered")

    return sorted(all_blocks), block_orbit_lengths


def regenerate_from_theorem_prose(proj_dir: Path) -> dict[str, dict[str, Any]]:
    """Independently regenerate all 11 designs from THEOREM.md prose + AST-read base tables."""
    regenerated: dict[str, dict[str, Any]] = {}

    # --- 1. 100 points: (11, 8) ---
    bases_11_8 = extract_python_constant(proj_dir / "mixed_11_8.py", "BASES")
    if len(bases_11_8) != 44:
        raise VerificationError(f"(11,8): expected 44 bases, got {len(bases_11_8)}")
    # Partition from mixed_11_8.py description:
    # 7 groups of 4 on 0..27 (columns mod 7 across layers 0..3),
    # 8 groups of 7 on 28..83 (layers 4..11),
    # 4 groups of 4 on 84..99.
    teams_100 = (
        [[i + 7 * j for j in range(4)] for i in range(7)]
        + [list(range(7 * j, 7 * j + 7)) for j in range(4, 12)]
        + [list(range(84 + 4 * k, 84 + 4 * k + 4)) for k in range(4)]
    )
    # Action from THEOREM.md:
    # On 7j+i < 84: i -> 2^r i + h (mod 7), j -> ((0 1 2)(4 5 6)(7 8 9))^r(j).
    # Shift 84..95 by 4r (mod 12), fix 96, shift 97..99 by r (mod 3).
    layer_step = {0: 1, 1: 2, 2: 0, 3: 3, 4: 5, 5: 6, 6: 4, 7: 8, 8: 9, 9: 7, 10: 10, 11: 11}
    perms_100 = []
    for r in range(3):
        for h in range(7):
            p = [0] * 100
            for j in range(12):
                j_img = j
                for _ in range(r):
                    j_img = layer_step[j_img]
                for i in range(7):
                    p[7 * j + i] = 7 * j_img + ((2 ** r) * i + h) % 7
            for x in range(12):
                p[84 + x] = 84 + (x + 4 * r) % 12
            p[96] = 96
            for x in range(3):
                p[97 + x] = 97 + (x + r) % 3
            perms_100.append(p)

    blocks_100, lens_100 = check_finite_group_and_orbits(
        "mixed_11_8 (v=100)", 100, perms_100, 21, teams_100, bases_11_8
    )
    expected_lens_100 = Counter({1: 1, 3: 5, 7: 2, 21: 36})
    if lens_100 != expected_lens_100:
        raise VerificationError(
            f"(11,8): orbit lengths {dict(lens_100)} != THEOREM.md {dict(expected_lens_100)}"
        )
    regenerated["mixed_11_8"] = {"teams": teams_100, "blocks": [list(b) for b in blocks_100]}
    print(f"  [OK] Regenerated (11,8): order 21, 44 bases -> {len(blocks_100)} blocks, orbits {dict(lens_100)}")

    # --- 2. 115 points: (20, 5) ---
    outer_20_5 = extract_python_constant(proj_dir / "mixed_20_5.py", "OUTER")
    inner_20_5 = extract_python_constant(proj_dir / "mixed_20_5.py", "INNER")
    if len(outer_20_5) != 49 or len(inner_20_5) != 13:
        raise VerificationError(f"(20,5): unexpected base counts {len(outer_20_5)}, {len(inner_20_5)}")

    # Outer: 4^14 7^4 31^1 on 0..114
    teams_115_outer = (
        [[a + i + 7 * j for j in range(4)] for a in (0, 28) for i in range(7)]
        + [list(range(a, a + 7)) for a in range(56, 84, 7)]
        + [list(range(84, 115))]
    )
    layer_step_115 = {0: 1, 1: 2, 2: 0, 3: 3, 4: 5, 5: 6, 6: 4, 7: 7, 8: 9, 9: 10, 10: 8, 11: 11}
    perms_115_outer = []
    for r in range(3):
        for h in range(7):
            p = [0] * 115
            for j in range(12):
                j_img = j
                for _ in range(r):
                    j_img = layer_step_115[j_img]
                for i in range(7):
                    p[7 * j + i] = 7 * j_img + ((2 ** r) * i + h) % 7
            for a in range(84, 114, 3):
                for i in range(3):
                    p[a + i] = a + (i + r) % 3
            p[114] = 114
            perms_115_outer.append(p)

    outer_blocks_115, outer_lens_115 = check_finite_group_and_orbits(
        "mixed_20_5 outer (v=115)", 115, perms_115_outer, 21, teams_115_outer, outer_20_5
    )
    if len(outer_blocks_115) != 987:
        raise VerificationError(f"(20,5): outer blocks {len(outer_blocks_115)} != 987")

    # Inner: 4^6 7^1 on 0..30 (cycles 6,6,6,6,3,3,1)
    teams_31_inner = [list(range(i, 24, 6)) for i in range(6)] + [list(range(24, 31))]
    perms_31_inner = []
    for h in range(6):
        p = []
        for length in [6, 6, 6, 6, 3, 3, 1]:
            base = len(p)
            p.extend(base + (i + h) % length for i in range(length))
        perms_31_inner.append(p)

    inner_blocks_31, inner_lens_31 = check_finite_group_and_orbits(
        "mixed_20_5 inner (v=31)", 31, perms_31_inner, 6, teams_31_inner, inner_20_5
    )
    if len(inner_blocks_31) != 68:
        raise VerificationError(f"(20,5): inner blocks {len(inner_blocks_31)} != 68")

    shifted_inner_115 = [tuple(84 + x for x in b) for b in inner_blocks_31]
    # Verify outer and inner cover disjoint sets of pairs
    outer_pairs_115 = {e for b in outer_blocks_115 for e in itertools.combinations(b, 2)}
    inner_pairs_115 = {e for b in shifted_inner_115 for e in itertools.combinations(b, 2)}
    if outer_pairs_115 & inner_pairs_115:
        raise VerificationError("(20,5): outer and inner blocks share pairs")

    teams_115 = teams_115_outer[:-1] + [[84 + x for x in g] for g in teams_31_inner]
    blocks_115 = sorted(outer_blocks_115 + shifted_inner_115)
    regenerated["mixed_20_5"] = {"teams": teams_115, "blocks": [list(b) for b in blocks_115]}
    print(
        f"  [OK] Regenerated (20,5): outer {len(outer_blocks_115)} (order 21) + "
        f"inner {len(shifted_inner_115)} (order 6) = {len(blocks_115)} blocks"
    )

    # --- 3. The 9 two-part cases from develop.py ---
    fill_table = extract_python_constant(proj_dir / "develop.py", "FILL")
    outer_table = extract_python_constant(proj_dir / "develop.py", "OUTER")

    if set(fill_table.keys()) != {28, 31, 43}:
        raise VerificationError(f"Unexpected FILL keys: {sorted(fill_table.keys())}")
    if set(outer_table.keys()) != set(DEVELOP_TABLE_SPECS.keys()):
        raise VerificationError("OUTER keys mismatch expected 9 cases")

    # Independently check all 3 FILL designs first
    fill_blocks_by_h: dict[int, list[tuple[int, int, int, int]]] = {}
    for h_size, (n_cols, cyc_lens, inner_bases) in sorted(fill_table.items()):
        if sum(cyc_lens) != h_size:
            raise VerificationError(f"FILL[{h_size}]: cycle lengths sum to {sum(cyc_lens)}")
        expected_fill_bases = {28: 8, 31: 13, 43: 16}[h_size]
        if len(inner_bases) != expected_fill_bases:
            raise VerificationError(
                f"FILL[{h_size}]: {len(inner_bases)} bases != {expected_fill_bases}"
            )
        order = math.lcm(*cyc_lens)
        perms_fill = []
        for shift in range(order):
            p = []
            for length in cyc_lens:
                base = len(p)
                p.extend(base + (i + shift) % length for i in range(length))
            perms_fill.append(p)
        fill_teams = [[i + j * n_cols for j in range(4)] for i in range(n_cols)]
        if 4 * n_cols < h_size:
            fill_teams.append(list(range(4 * n_cols, h_size)))
        f_blocks, f_lens = check_finite_group_and_orbits(
            f"FILL h={h_size}", h_size, perms_fill, order, fill_teams, inner_bases
        )
        # Also directly verify FILL itself as a 4-GDD of type 4^n or 4^n 7^1!
        s_fill = 1 if h_size > 4 * n_cols else 0
        verify_gdd_from_definition(fill_teams, [list(b) for b in f_blocks], n_cols, s_fill)
        fill_blocks_by_h[h_size] = f_blocks
        print(
            f"  [OK] Verified FILL h={h_size} (4^{n_cols}"
            f"{' 7^1' if s_fill else ''}): order {order}, {len(inner_bases)} bases -> {len(f_blocks)} blocks"
        )

    # Now independently regenerate each of the 9 two-part cases from THEOREM.md prose
    for (t, s), (period, f_cycles, batches, tail, outer_bases) in outer_table.items():
        v = 4 * t + 7 * s
        m = sum(batches)
        stop = f_cycles * period + 6 * m
        h_size = v - stop
        spec_order, spec_obases, spec_h, spec_m, spec_oblocks, spec_iblocks = DEVELOP_TABLE_SPECS[(t, s)]

        if (period, len(outer_bases), h_size, m) != (spec_order, spec_obases, spec_h, spec_m):
            raise VerificationError(
                f"({t},{s}): metadata {(period, len(outer_bases), h_size, m)} "
                f"!= THEOREM.md {(spec_order, spec_obases, spec_h, spec_m)}"
            )
        if m % 4 != 0:
            raise VerificationError(f"({t},{s}): m={m} not divisible by 4")

        if (t, s) == (3, 13):
            # Product action C_3 x C_6 from THEOREM.md prose:
            # Four copies of C_3 x C_6, labeled 18k + 6i + j (0<=k<4, 0<=i<3, 0<=j<6).
            # Group in copy k by linear form (i, j-i, j, j+i) mod 3, attaching 72+3k+val.
            # Translate by (a,b): copy k shifts (i,j)->(i+a mod 3, j+b mod 6);
            # triples 72..83 shift by form_k(a,b) mod 3;
            # two 3x3 arrays at 84 and 93 shift by (a,b) mod 3; fix 102.
            if stop != 72 or h_size != 31 or m != 12:
                raise VerificationError("(3,13): unexpected parameters")
            outer_teams = [[72 + idx] for idx in range(12)]
            for k in range(4):
                for i in range(3):
                    for j in range(6):
                        x = 18 * k + 6 * i + j
                        vals = (i, j - i, j, j + i)
                        r = vals[k] % 3
                        outer_teams[3 * k + r].append(x)
            outer_teams = [sorted(g) for g in outer_teams]
            perms_outer = []
            for a in range(3):
                for b in range(6):
                    p = [0] * 103
                    for k in range(4):
                        for i in range(3):
                            for j in range(6):
                                p[18 * k + 6 * i + j] = 18 * k + 6 * ((i + a) % 3) + ((j + b) % 6)
                    shifts = (a, b - a, b, b + a)
                    for k in range(4):
                        for r in range(3):
                            p[72 + 3 * k + r] = 72 + 3 * k + (r + shifts[k]) % 3
                    for z in (84, 93):
                        for i in range(3):
                            for j in range(3):
                                p[z + 3 * i + j] = z + 3 * ((i + a) % 3) + ((j + b) % 3)
                    p[102] = 102
                    perms_outer.append(p)
        else:
            if stop % period != 0:
                raise VerificationError(f"({t},{s}): stop={stop} not a multiple of period={period}")
            lengths = [period] * (stop // period) + list(batches) + list(tail)
            if sum(lengths) != v:
                raise VerificationError(f"({t},{s}): cycle sum {sum(lengths)} != v={v}")
            if math.lcm(*lengths) != period:
                raise VerificationError(f"({t},{s}): lcm(lengths)={math.lcm(*lengths)} != {period}")
            perms_outer = []
            for shift in range(period):
                p = []
                for length in lengths:
                    base = len(p)
                    p.extend(base + (i + shift) % length for i in range(length))
                perms_outer.append(p)

            outer_teams = []
            # Groups of 4 outside H: residue classes within a full cycle, except (17,5) uses mod 6 within pairs of cycles
            width = 2 * period if (t, s) == (17, 5) else period
            for start in range(0, f_cycles * period, width):
                step = width // 4
                for residue in range(step):
                    outer_teams.append([start + residue + c * step for c in range(4)])
            # Batches of groups of 7: 6*b outside points grouped by residue mod b + 1 point in H
            pos_out = f_cycles * period
            pos_in = stop
            for b in batches:
                for residue in range(b):
                    grp = [pos_out + residue + c * b for c in range(6)] + [pos_in + residue]
                    outer_teams.append(grp)
                pos_out += 6 * b
                pos_in += b

        # Check outer permutation group and pair-orbit exact cover (ignoring pairs inside H)
        used_by_outer = {x for g in outer_teams for x in g}
        unused_in_h = sorted(set(range(v)) - used_by_outer)
        outer_partition_for_orbit = outer_teams + ([unused_in_h] if unused_in_h else [])
        outer_blocks, _ = check_finite_group_and_orbits(
            f"Outer ({t},{s})",
            v,
            perms_outer,
            period,
            outer_partition_for_orbit,
            outer_bases,
            hole_start=stop,
        )
        if len(outer_blocks) != spec_oblocks:
            raise VerificationError(
                f"({t},{s}): outer blocks {len(outer_blocks)} != THEOREM.md {spec_oblocks}"
            )

        # Relabel FILL[h_size] so column i becomes consecutive labels stop + 4*i .. stop + 4*i + 3
        n_cols, _, _ = fill_table[h_size]
        relabel_map: dict[int, int] = {}
        for x in range(h_size):
            if x < 4 * n_cols:
                col = x % n_cols
                row = x // n_cols
                relabel_map[x] = stop + 4 * col + row
            else:
                relabel_map[x] = stop + x

        if sorted(relabel_map.values()) != list(range(stop, v)):
            raise VerificationError(f"({t},{s}): relabel_map is not a bijection onto H")

        inner_blocks = [tuple(sorted(relabel_map[x] for x in blk)) for blk in fill_blocks_by_h[h_size]]
        final_teams = list(outer_teams)
        split_count = m // 4
        for col in range(n_cols):
            col_pts = tuple(relabel_map[col + row * n_cols] for row in range(4))
            if col < split_count:
                # Split column: these 4 points belong to 4 distinct outer 7-groups -> add as a block
                inner_blocks.append(col_pts)
            else:
                final_teams.append(list(col_pts))
        if h_size > 4 * n_cols:
            final_teams.append(list(range(stop + 4 * n_cols, v)))

        if len(inner_blocks) != spec_iblocks:
            raise VerificationError(
                f"({t},{s}): inner blocks {len(inner_blocks)} != THEOREM.md {spec_iblocks}"
            )

        # Verify disjointness of pairs between outer and inner+split blocks
        out_pairs = {e for b in outer_blocks for e in itertools.combinations(b, 2)}
        in_pairs = {e for b in inner_blocks for e in itertools.combinations(b, 2)}
        if out_pairs & in_pairs:
            raise VerificationError(f"({t},{s}): outer and inner blocks share pairs")
        if any(a >= stop and b >= stop for a, b in out_pairs):
            raise VerificationError(f"({t},{s}): outer block covers a pair inside H")
        if any(a < stop or b < stop for a, b in in_pairs):
            raise VerificationError(f"({t},{s}): inner block leaves H")

        all_blocks = sorted(outer_blocks + inner_blocks)
        regenerated[f"mixed_{t}_{s}"] = {
            "teams": final_teams,
            "blocks": [list(b) for b in all_blocks],
        }
        print(
            f"  [OK] Regenerated ({t},{s}): outer {len(outer_blocks)} (order {period}) + "
            f"inner+splits {len(inner_blocks)} (h={h_size}, m={m}) = {len(all_blocks)} blocks"
        )

    return regenerated


def run_adversarial_tests(
    label: str,
    teams: list[list[int]],
    blocks: list[list[int]],
    t: int,
    s: int,
    rng: random.Random,
) -> dict[str, int]:
    """Run relabeling invariance + structural & degree-preserving corruption tests."""
    v = 4 * t + 7 * s
    pt_group = {x: gid for gid, grp in enumerate(teams) for x in grp}

    # A. 10 random vertex relabelings MUST PASS
    relabels_passed = 0
    for _ in range(10):
        perm = list(range(v))
        rng.shuffle(perm)
        r_teams = [[perm[x] for x in grp] for grp in teams]
        rng.shuffle(r_teams)
        r_blocks = [[perm[x] for x in blk] for blk in blocks]
        rng.shuffle(r_blocks)
        verify_gdd_from_definition(r_teams, r_blocks, t, s)
        relabels_passed += 1

    def expect_reject(mut_name: str, m_teams: Any, m_blocks: Any) -> None:
        try:
            verify_gdd_from_definition(m_teams, m_blocks, t, s)
        except VerificationError:
            return
        raise AssertionError(f"{label}: checker FAILED to reject corruption {mut_name!r}")

    # B. 10 structural corruptions MUST FAIL
    structural_rejected = 0

    # 1. Missing block
    expect_reject("drop_block", teams, blocks[:-1])
    structural_rejected += 1

    # 2. Duplicate block
    expect_reject("dup_block", teams, blocks + [blocks[0]])
    structural_rejected += 1

    # 3. Permuted duplicate block replacing another block
    perm_dup = [blocks[0][3], blocks[0][1], blocks[0][0], blocks[0][2]]
    expect_reject("permuted_dup_replace", teams, [blocks[0], perm_dup] + blocks[2:])
    structural_rejected += 1

    # 4. Wrong block size (3 points)
    expect_reject("block_size_3", teams, [blocks[0][:3]] + blocks[1:])
    structural_rejected += 1

    # 5. Wrong block size (5 points)
    extra_pt = next(x for x in range(v) if x not in blocks[0])
    expect_reject("block_size_5", teams, [blocks[0] + [extra_pt]] + blocks[1:])
    structural_rejected += 1

    # 6. Repeated point inside a block
    b0 = blocks[0]
    expect_reject("repeated_point_in_block", teams, [[b0[0], b0[0], b0[2], b0[3]]] + blocks[1:])
    structural_rejected += 1

    # 7. Out-of-range point
    expect_reject("out_of_range", teams, [[v, b0[1], b0[2], b0[3]]] + blocks[1:])
    structural_rejected += 1

    # 8. Intra-group pair edit (replace b0[3] with a teammate of b0[0])
    teammate = next(x for x in teams[pt_group[b0[0]]] if x != b0[0])
    expect_reject("intra_group_edit", teams, [[b0[0], b0[1], b0[2], teammate]] + blocks[1:])
    structural_rejected += 1

    # 9. Swap two points across different teams in declared partition (keeps sizes, breaks blocks)
    bad_teams = [list(g) for g in teams]
    bad_teams[0][0], bad_teams[1][0] = bad_teams[1][0], bad_teams[0][0]
    expect_reject("team_label_swap", bad_teams, blocks)
    structural_rejected += 1

    # 10. Split a 7-team into 4 + 3 (invalid partition)
    idx7 = next(i for i, g in enumerate(teams) if len(g) == 7)
    bad_split = [list(g) for i, g in enumerate(teams) if i != idx7] + [
        teams[idx7][:4],
        teams[idx7][4:],
    ]
    expect_reject("split_team_7", bad_split, blocks)
    structural_rejected += 1

    # C. 20 degree-preserving 2-block swaps MUST FAIL
    deg2_rejected = 0
    attempts = 0
    while deg2_rejected < 20 and attempts < 2000:
        attempts += 1
        i, j = rng.sample(range(len(blocks)), 2)
        bi, bj = list(blocks[i]), list(blocks[j])
        ai = rng.randrange(4)
        aj = rng.randrange(4)
        if bi[ai] in bj or bj[aj] in bi:
            continue
        new_bi = list(bi)
        new_bj = list(bj)
        new_bi[ai], new_bj[aj] = new_bj[aj], new_bi[ai]
        if frozenset(new_bi) == frozenset(bi):
            continue
        mut_blocks = list(blocks)
        mut_blocks[i] = new_bi
        mut_blocks[j] = new_bj
        expect_reject(f"deg_preserving_2swap_{deg2_rejected}", teams, mut_blocks)
        deg2_rejected += 1
    if deg2_rejected != 20:
        raise AssertionError(f"{label}: could not generate 20 degree-preserving 2-swaps")

    # D. 10 degree-preserving 3-block cyclic swaps MUST FAIL
    deg3_rejected = 0
    attempts = 0
    while deg3_rejected < 10 and attempts < 3000:
        attempts += 1
        i, j, k = rng.sample(range(len(blocks)), 3)
        bi, bj, bk = list(blocks[i]), list(blocks[j]), list(blocks[k])
        ai, aj, ak = rng.randrange(4), rng.randrange(4), rng.randrange(4)
        xi, xj, xk = bi[ai], bj[aj], bk[ak]
        if len({xi, xj, xk}) < 3:
            continue
        if xk in bi or xi in bj or xj in bk:
            continue
        nbi, nbj, nbk = list(bi), list(bj), list(bk)
        nbi[ai], nbj[aj], nbk[ak] = xk, xi, xj
        mut_blocks = list(blocks)
        mut_blocks[i] = nbi
        mut_blocks[j] = nbj
        mut_blocks[k] = nbk
        expect_reject(f"deg_preserving_3swap_{deg3_rejected}", teams, mut_blocks)
        deg3_rejected += 1
    if deg3_rejected != 10:
        raise AssertionError(f"{label}: could not generate 10 degree-preserving 3-swaps")

    # E. 10 team-preserving AND degree-preserving 2-block swaps MUST FAIL
    # Swaps two distinct members of the SAME team between two blocks that do not
    # share any other vertex in common: preserves every degree AND keeps zero intra-group pairs!
    team_deg_rejected = 0
    blocks_by_group: dict[int, list[tuple[int, int]]] = {}
    for bidx, blk in enumerate(blocks):
        for pos, pt in enumerate(blk):
            blocks_by_group.setdefault(pt_group[pt], []).append((bidx, pos))
    group_ids = list(blocks_by_group.keys())
    attempts = 0
    while team_deg_rejected < 10 and attempts < 5000:
        attempts += 1
        gid = rng.choice(group_ids)
        occs = blocks_by_group[gid]
        (i, pi), (j, pj) = rng.sample(occs, 2)
        if i == j:
            continue
        bi, bj = list(blocks[i]), list(blocks[j])
        if bi[pi] == bj[pj]:
            continue
        nbi, nbj = list(bi), list(bj)
        nbi[pi], nbj[pj] = bj[pj], bi[pi]
        # Verify zero intra-group pairs in both modified blocks
        if len({pt_group[x] for x in nbi}) != 4 or len({pt_group[x] for x in nbj}) != 4:
            continue
        mut_blocks = list(blocks)
        mut_blocks[i] = nbi
        mut_blocks[j] = nbj
        expect_reject(f"team_and_deg_preserving_2swap_{team_deg_rejected}", teams, mut_blocks)
        team_deg_rejected += 1
    if team_deg_rejected != 10:
        raise AssertionError(f"{label}: could not generate 10 team+deg-preserving swaps")

    return {
        "relabels": relabels_passed,
        "structural": structural_rejected,
        "deg2_swaps": deg2_rejected,
        "deg3_swaps": deg3_rejected,
        "team_deg_swaps": team_deg_rejected,
    }


def verify_control_td4_4() -> None:
    """Sanity-check our verifier on a hand-built TD(4,4) (type 4^4, v=16, 16 blocks)."""
    # Affine plane AG(2,4) minus one parallel class -> groups = vertical lines in F_4 x F_4.
    # F_4 = {0, 1, 2, 3} with addition = XOR, multiplication table below.
    mul = [
        [0, 0, 0, 0],
        [0, 1, 2, 3],
        [0, 2, 3, 1],
        [0, 3, 1, 2],
    ]
    teams = [[4 * x + y for y in range(4)] for x in range(4)]
    blocks = []
    for m in range(4):
        for c in range(4):
            blk = [4 * x + (mul[m][x] ^ c) for x in range(4)]
            blocks.append(blk)
    res = verify_gdd_from_definition(teams, blocks, 4, 0)
    if res["blocks"] != 16 or res["covered_pairs"] != 96 or res["absent_pairs"] != 24:
        raise VerificationError(f"Control TD(4,4) gave unexpected counts: {res}")
    # Also verify a degree-preserving swap fails on the control
    bad = list(blocks)
    bad[0] = [blocks[0][0], blocks[0][1], blocks[0][2], blocks[1][3]]
    bad[1] = [blocks[1][0], blocks[1][1], blocks[1][2], blocks[0][3]]
    try:
        verify_gdd_from_definition(teams, bad, 4, 0)
    except VerificationError:
        print("  [OK] Control TD(4,4) (v=16, 16 blocks) passed + rejected degree-preserving swap")
        return
    raise AssertionError("Control TD(4,4) failed to reject swap")


def verify_theorem_md_tables(proj_dir: Path) -> None:
    """Parse THEOREM.md markdown tables and verify every numeric entry."""
    md_path = proj_dir / "THEOREM.md"
    if not md_path.exists():
        raise VerificationError(f"Missing {md_path}")
    text = md_path.read_text(encoding="utf-8")

    # Table 1 rows: | v | (t,s) | d4, d7 | blocks | covered | absent |
    t1_re = re.compile(
        r"^\|\s*(\d+)\s*\|\s*\((\d+),(\d+)\)\s*\|\s*(\d+),\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|$"
    )
    # Table 2 rows: | (t,s) | action | outer_bases | h | m | outer_blocks | inner_blocks |
    t2_re = re.compile(
        r"^\|\s*\((\d+),(\d+)\)\s*\|\s*[^|]+\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|$"
    )
    found_t1: dict[tuple[int, int], tuple[int, int, int, int, int, int]] = {}
    found_t2: dict[tuple[int, int], tuple[int, int, int, int, int]] = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        m1 = t1_re.match(line)
        if m1:
            v, t, s, d4, d7, blks, cov, ab = map(int, m1.groups())
            found_t1[(t, s)] = (v, d4, d7, blks, cov, ab)
            continue
        m2 = t2_re.match(line)
        if m2:
            t, s, obases, h, m_val, oblks, iblks = map(int, m2.groups())
            found_t2[(t, s)] = (obases, h, m_val, oblks, iblks)

    if found_t1 != NEW_CASE_SPECS:
        raise VerificationError(
            f"THEOREM.md Table 1 mismatch:\n  found={found_t1}\n  expected={NEW_CASE_SPECS}"
        )
    expected_t2 = {
        k: (obases, h, m_val, oblks, iblks)
        for k, (_ord, obases, h, m_val, oblks, iblks) in DEVELOP_TABLE_SPECS.items()
    }
    if found_t2 != expected_t2:
        raise VerificationError(
            f"THEOREM.md Table 2 mismatch:\n  found={found_t2}\n  expected={expected_t2}"
        )
    print(
        f"  [OK] THEOREM.md tables verified: {len(found_t1)} summary rows and "
        f"{len(found_t2)} two-part rows match computed figures exactly"
    )


def load_earlier_bytes(
    stem: str, earlier_dir: Path | None, fetch_pinned: bool
) -> tuple[bytes, str]:
    filename = f"{stem}.json"
    if earlier_dir is not None:
        raw = (earlier_dir / filename).read_bytes()
        source = str(earlier_dir / filename)
    elif fetch_pinned:
        url = f"{PINNED_RAW_BASE}/{filename}"
        req = urllib.request.Request(url, headers={"User-Agent": "MultitudeIndependentCheck/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        source = url
    else:
        raise VerificationError("Neither --earlier nor --fetch-pinned was supplied")
    return raw, source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory containing schedules.json, mixed_11_8.py, mixed_20_5.py, develop.py",
    )
    parser.add_argument(
        "--earlier",
        type=Path,
        default=None,
        help="Local checkout of pinned commit 885138ddd144483f93d9c6fa9fdadbfe36d9d053",
    )
    parser.add_argument(
        "--fetch-pinned",
        action="store_true",
        help="Fetch the 3 earlier JSON witnesses directly from GitHub at the pinned commit",
    )
    parser.add_argument(
        "--skip-mutations",
        action="store_true",
        help="Skip adversarial mutation tests (default: run full mutation suite)",
    )
    args = parser.parse_args()
    proj_dir: Path = args.project_dir
    rng = random.Random(20261220)

    print("=== 1. Control check, Theorem 4.1 hypothesis arithmetic, and THEOREM.md tables ===")
    verify_control_td4_4()
    verify_theorem_md_tables(proj_dir)

    if len(THEOREM_4_1_EXCEPTIONS) != 14 or len(set(THEOREM_4_1_EXCEPTIONS)) != 14:
        raise VerificationError("Exception list length mismatch")
    for v, t, s in THEOREM_4_1_EXCEPTIONS:
        if v != 4 * t + 7 * s:
            raise VerificationError(f"v mismatch for {(v,t,s)}")
        if not (t >= 0 and s >= 0 and (t + s) % 3 == 1 and s % 4 in (0, 1) and max(t, s) >= 4):
            raise VerificationError(f"Theorem 4.1 hypothesis failed for {(v,t,s)}")
    print("  [OK] All 14 Theorem 4.1 exceptions satisfy v=4t+7s, t+s=1(mod 3), s=0,1(mod 4), max(t,s)>=4")

    print("\n=== 2. Independent regeneration from THEOREM.md prose & AST-only base tables ===")
    regenerated = regenerate_from_theorem_prose(proj_dir)

    print("\n=== 3. Direct definition check of all 11 new schedules in schedules.json ===")
    sched_path = proj_dir / "schedules.json"
    sched_data = strict_json_loads(sched_path.read_text(encoding="utf-8"))
    expected_keys = {f"mixed_{t}_{s}" for t, s in NEW_CASE_SPECS}
    if set(sched_data.keys()) != expected_keys:
        raise VerificationError(f"schedules.json keys mismatch: {sorted(sched_data.keys())}")

    new_blocks_total = 0
    new_pairs_total = 0

    for (t, s), (spec_v, spec_d4, spec_d7, spec_blks, spec_cov, spec_abs) in NEW_CASE_SPECS.items():
        key = f"mixed_{t}_{s}"
        entry = sched_data[key]
        if set(entry.keys()) != {"teams", "blocks"}:
            raise VerificationError(f"{key}: unexpected keys {sorted(entry.keys())}")

        # Exact match with independent regeneration (both canonical JSON and set equality)
        reg = regenerated[key]
        if entry != reg:
            raise VerificationError(f"{key}: schedules.json differs from independent regeneration")

        # Also check standalone convenience JSON file if present
        indiv = proj_dir / f"{key}.json"
        if indiv.exists():
            indiv_data = strict_json_loads(indiv.read_text(encoding="utf-8"))
            if indiv_data != entry:
                raise VerificationError(f"{key}.json differs from schedules.json[{key!r}]")

        # Direct mathematical verification from definition
        stats = verify_gdd_from_definition(entry["teams"], entry["blocks"], t, s)
        if (
            stats["v"] != spec_v
            or (spec_v - 4) // 3 != spec_d4
            or (spec_v - 7) // 3 != spec_d7
            or stats["blocks"] != spec_blks
            or stats["covered_pairs"] != spec_cov
            or stats["absent_pairs"] != spec_abs
        ):
            raise VerificationError(f"{key}: stats {stats} mismatch THEOREM.md spec")

        mut_summary = ""
        if not args.skip_mutations:
            m = run_adversarial_tests(key, entry["teams"], entry["blocks"], t, s, rng)
            mut_summary = (
                f" | mut: {m['relabels']} relabels OK, "
                f"{m['structural']} struct + {m['deg2_swaps']} 2-swap + "
                f"{m['deg3_swaps']} 3-swap + {m['team_deg_swaps']} team+deg-swap REJECTED"
            )

        new_blocks_total += stats["blocks"]
        new_pairs_total += stats["total_pairs"]
        print(
            f"  [PASS] {key:11s} v={stats['v']:3d} blocks={stats['blocks']:4d} "
            f"covered={stats['covered_pairs']:4d} absent={stats['absent_pairs']:3d}{mut_summary}"
        )

    if new_blocks_total != 12729 or new_pairs_total != 79665:
        raise VerificationError(
            f"11-case totals ({new_blocks_total} blocks, {new_pairs_total} pairs) != (12729, 79665)"
        )
    print(f"  => ALL 11 NEW CASES PASSED: {new_blocks_total} blocks, {new_pairs_total} unordered pairs")

    # Check all 3 pinned earlier schedules if supplied, fetched, or present in parent dir
    earlier_dir = args.earlier
    if earlier_dir is None and not args.fetch_pinned:
        parent = proj_dir.parent
        if all((parent / f"mixed_{t}_{s}.json").exists() for t, s in EARLIER_CASES):
            earlier_dir = parent

    if earlier_dir is not None or args.fetch_pinned:
        print("\n=== 4. Direct verification of 3 pinned earlier witnesses ===")
        earlier_blocks_total = 0
        earlier_pairs_total = 0
        for (t, s), (spec_blks, spec_sha) in EARLIER_CASES.items():
            stem = f"mixed_{t}_{s}"
            raw, src = load_earlier_bytes(stem, earlier_dir, args.fetch_pinned)
            got_sha = hashlib.sha256(raw).hexdigest()
            if got_sha != spec_sha:
                raise VerificationError(
                    f"{stem}: SHA-256 {got_sha} != pinned {spec_sha} (from {src})"
                )
            entry = strict_json_loads(raw.decode("utf-8"))
            if set(entry.keys()) != {"teams", "blocks"}:
                raise VerificationError(f"{stem}: unexpected keys")
            stats = verify_gdd_from_definition(entry["teams"], entry["blocks"], t, s)
            if stats["blocks"] != spec_blks:
                raise VerificationError(f"{stem}: block count {stats['blocks']} != {spec_blks}")
            mut_summary = ""
            if not args.skip_mutations:
                m = run_adversarial_tests(stem, entry["teams"], entry["blocks"], t, s, rng)
                mut_summary = (
                    f" | mut: {m['relabels']} relabels OK, "
                    f"{m['structural']} struct + {m['deg2_swaps']} 2-swap + "
                    f"{m['deg3_swaps']} 3-swap + {m['team_deg_swaps']} team+deg-swap REJECTED"
                )
            earlier_blocks_total += stats["blocks"]
            earlier_pairs_total += stats["total_pairs"]
            print(
                f"  [PASS] {stem:11s} v={stats['v']:3d} blocks={stats['blocks']:4d} "
                f"sha256={got_sha[:12]}...{mut_summary}"
            )

        all_blocks = new_blocks_total + earlier_blocks_total
        all_pairs = new_pairs_total + earlier_pairs_total
        if all_blocks != 14105 or all_pairs != 88446:
            raise VerificationError(
                f"14-case totals ({all_blocks} blocks, {all_pairs} pairs) != (14105, 88446)"
            )
        print(
            f"  => ALL 14 THEOREM 4.1 CASES PASSED: {all_blocks} blocks, {all_pairs} unordered pairs"
        )

    print("\nALL INDEPENDENT CHECKS PASSED.")


if __name__ == "__main__":
    main()
