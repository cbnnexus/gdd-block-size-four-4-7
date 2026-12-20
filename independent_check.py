"""Independent exact verifier for index-one 4-GDDs of type 4^a 7^b.

Written from first principles purely from the mathematical definition of a
group divisible design (V, G, B) with block size k = 4 and index lambda = 1,
without reading any finder code.
"""

from __future__ import annotations

import argparse
from collections import Counter, deque
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from typing import Any


class VerificationError(ValueError):
    """Raised when a candidate 4-GDD violates the mathematical definition."""


def _is_exact_int(value: Any) -> bool:
    return type(value) is int


def verify_4gdd(
    data: Any,
    n4: int,
    n7: int,
    *,
    require_canonical_labels: bool = True,
) -> dict[str, Any]:
    """Verify that `data` is an exact index-one 4-GDD of type 4^n4 7^n7."""
    if not isinstance(data, dict):
        raise VerificationError("Top-level JSON must be an object.")
    if "teams" not in data or "blocks" not in data:
        raise VerificationError("JSON object must contain 'teams' and 'blocks'.")

    raw_teams = data["teams"]
    raw_blocks = data["blocks"]
    if not isinstance(raw_teams, list) or not isinstance(raw_blocks, list):
        raise VerificationError("'teams' and 'blocks' must both be lists.")

    v = 4 * n4 + 7 * n7
    if (v - 4) % 3 != 0 or (v - 7) % 3 != 0:
        raise VerificationError(f"Type 4^{n4} 7^{n7} fails divisibility on point degrees (v={v}).")

    total_pairs = v * (v - 1) // 2
    forbidden_pairs = n4 * 6 + n7 * 21
    required_pairs = total_pairs - forbidden_pairs
    if required_pairs % 6 != 0:
        raise VerificationError(
            f"Type 4^{n4} 7^{n7} fails divisibility on block count (required_pairs={required_pairs})."
        )
    expected_blocks = required_pairs // 6

    # 1. Validate groups (teams) as a partition of V of type 4^n4 7^n7.
    if len(raw_teams) != n4 + n7:
        raise VerificationError(
            f"Expected {n4 + n7} teams, found {len(raw_teams)}."
        )

    team_of: dict[int, int] = {}
    team_size_of: dict[int, int] = {}
    declared_teams: list[frozenset[int]] = []
    size_counts: Counter[int] = Counter()

    for t_idx, team in enumerate(raw_teams):
        if not isinstance(team, list):
            raise VerificationError(f"Team {t_idx} is not a list.")
        if not all(_is_exact_int(pt) for pt in team):
            raise VerificationError(f"Team {t_idx} contains a non-integer point.")
        t_set = frozenset(team)
        if len(t_set) != len(team):
            raise VerificationError(f"Team {t_idx} contains duplicate points.")
        if len(t_set) not in (4, 7):
            raise VerificationError(f"Team {t_idx} has invalid size {len(t_set)}.")
        for pt in t_set:
            if pt in team_of:
                raise VerificationError(
                    f"Point {pt} appears in multiple teams ({team_of[pt]} and {t_idx})."
                )
            team_of[pt] = t_idx
            team_size_of[pt] = len(t_set)
        declared_teams.append(t_set)
        size_counts[len(t_set)] += 1

    if size_counts[4] != n4 or size_counts[7] != n7 or len(size_counts) > 2:
        raise VerificationError(
            f"Expected team type 4^{n4} 7^{n7}, found {dict(size_counts)}."
        )

    points = sorted(team_of.keys())
    if len(points) != v:
        raise VerificationError(f"Expected {v} points, found {len(points)}.")
    if require_canonical_labels and points != list(range(v)):
        raise VerificationError(f"Point labels must be exactly 0..{v - 1}.")

    pt_to_idx = {pt: idx for idx, pt in enumerate(points)}

    # 2. Validate blocks: size 4, exact ints, distinct points, distinct blocks,
    #    at most one point per group, exact block count.
    if len(raw_blocks) != expected_blocks:
        raise VerificationError(
            f"Expected {expected_blocks} blocks, found {len(raw_blocks)}."
        )

    seen_blocks: set[frozenset[int]] = set()
    pair_matrix = [[0] * v for _ in range(v)]
    degrees = [0] * v

    for b_idx, block in enumerate(raw_blocks):
        if not isinstance(block, list):
            raise VerificationError(f"Block {b_idx} is not a list.")
        if len(block) != 4:
            raise VerificationError(f"Block {b_idx} has size {len(block)} != 4.")
        if not all(_is_exact_int(pt) for pt in block):
            raise VerificationError(f"Block {b_idx} contains a non-integer point.")
        b_set = frozenset(block)
        if len(b_set) != 4:
            raise VerificationError(f"Block {b_idx} has repeated points: {block}.")
        for pt in b_set:
            if pt not in team_of:
                raise VerificationError(f"Block {b_idx} contains unknown point {pt}.")
        if b_set in seen_blocks:
            raise VerificationError(f"Duplicate block detected at index {b_idx}: {sorted(b_set)}.")
        seen_blocks.add(b_set)

        # Direct check: block meets every team in at most one point.
        hit_teams = {team_of[pt] for pt in b_set}
        if len(hit_teams) != 4:
            raise VerificationError(
                f"Block {b_idx} ({sorted(b_set)}) contains teammates."
            )

        idxs = [pt_to_idx[pt] for pt in b_set]
        for i in idxs:
            degrees[i] += 1
        for i, j in combinations(idxs, 2):
            pair_matrix[i][j] += 1
            pair_matrix[j][i] += 1

    # 3. Exhaustively check all v*(v-1)/2 unordered pairs.
    covered_pairs = 0
    zero_pairs = 0
    for i in range(v):
        if pair_matrix[i][i] != 0:
            raise VerificationError(f"Nonzero diagonal pair count at index {i}.")
        pi = points[i]
        ti = team_of[pi]
        for j in range(i + 1, v):
            pj = points[j]
            tj = team_of[pj]
            c = pair_matrix[i][j]
            if c != pair_matrix[j][i]:
                raise VerificationError("Internal asymmetry in pair count matrix.")
            if ti == tj:
                if c != 0:
                    raise VerificationError(
                        f"Teammates ({pi}, {pj}) meet {c} times (must be 0)."
                    )
                zero_pairs += 1
            else:
                if c != 1:
                    raise VerificationError(
                        f"Non-teammates ({pi}, {pj}) meet {c} times (must be 1)."
                    )
                covered_pairs += 1

    if zero_pairs != forbidden_pairs or covered_pairs != required_pairs:
        raise VerificationError(
            f"Pair totals mismatch: zero={zero_pairs} (exp {forbidden_pairs}), "
            f"covered={covered_pairs} (exp {required_pairs})."
        )
    if covered_pairs != 6 * len(seen_blocks):
        raise VerificationError("Covered pairs do not equal 6 * |B|.")

    # 4. Recover partition purely from missing pairs (count == 0 graph).
    visited = [False] * v
    recovered_teams: list[frozenset[int]] = []
    for start in range(v):
        if visited[start]:
            continue
        comp: list[int] = []
        queue: deque[int] = deque([start])
        visited[start] = True
        while queue:
            u = queue.popleft()
            comp.append(u)
            for w in range(v):
                if w != u and pair_matrix[u][w] == 0 and not visited[w]:
                    visited[w] = True
                    queue.append(w)
        # Verify the missing-pair component is a complete clique.
        for a, b in combinations(comp, 2):
            if pair_matrix[a][b] != 0:
                raise VerificationError(
                    f"Missing-pair component {comp} is not a clique: ({points[a]}, {points[b]}) met."
                )
        recovered_teams.append(frozenset(points[u] for u in comp))

    if set(recovered_teams) != set(declared_teams):
        raise VerificationError(
            "Teams recovered from missing pairs do not match declared teams."
        )
    recovered_sizes = Counter(len(t) for t in recovered_teams)
    if recovered_sizes[4] != n4 or recovered_sizes[7] != n7 or len(recovered_sizes) > 2:
        raise VerificationError(
            f"Recovered team sizes {dict(recovered_sizes)} do not match 4^{n4} 7^{n7}."
        )

    # 5. Check point degrees explicitly: (v - g) / 3.
    expected_deg4 = (v - 4) // 3
    expected_deg7 = (v - 7) // 3
    for i, pt in enumerate(points):
        exp_deg = expected_deg4 if team_size_of[pt] == 4 else expected_deg7
        if degrees[i] != exp_deg:
            raise VerificationError(
                f"Point {pt} (team size {team_size_of[pt]}) has degree {degrees[i]} != {exp_deg}."
            )
    if sum(degrees) != 4 * len(seen_blocks):
        raise VerificationError("Degree sum does not equal 4 * |B|.")

    return {
        "v": v,
        "type": f"4^{n4} 7^{n7}",
        "blocks": len(seen_blocks),
        "required_pairs": required_pairs,
        "forbidden_pairs": forbidden_pairs,
        "deg_on_4": expected_deg4,
        "deg_on_7": expected_deg7,
    }


def _relabel_design(
    data: dict[str, Any],
    mapping: dict[int, int],
    rng: random.Random,
) -> dict[str, Any]:
    teams = []
    for team in data["teams"]:
        t = [mapping[p] for p in team]
        rng.shuffle(t)
        teams.append(t)
    rng.shuffle(teams)

    blocks = []
    for block in data["blocks"]:
        b = [mapping[p] for p in block]
        rng.shuffle(b)
        blocks.append(b)
    rng.shuffle(blocks)
    return {"teams": teams, "blocks": blocks}


def run_relabeling_tests(data: dict[str, Any], n4: int, n7: int, seed: int = 20261220) -> int:
    rng = random.Random(seed)
    v = 4 * n4 + 7 * n7
    passed = 0

    # 20 canonical relabelings (permutations of 0..v-1).
    for _ in range(20):
        perm = list(range(v))
        rng.shuffle(perm)
        mapping = {i: perm[i] for i in range(v)}
        relabeled = _relabel_design(data, mapping, rng)
        verify_4gdd(relabeled, n4, n7, require_canonical_labels=True)
        passed += 1

    # 5 arbitrary non-canonical integer labelings.
    for k in range(5):
        labels = [1000 * (k + 1) + 17 * i - 500 for i in range(v)]
        rng.shuffle(labels)
        mapping = {i: labels[i] for i in range(v)}
        relabeled = _relabel_design(data, mapping, rng)
        verify_4gdd(relabeled, n4, n7, require_canonical_labels=False)
        passed += 1

    return passed


def _expect_reject(label: str, corrupted: Any, n4: int, n7: int) -> None:
    try:
        verify_4gdd(corrupted, n4, n7, require_canonical_labels=True)
    except VerificationError:
        return
    raise AssertionError(f"Checker FAILED TO REJECT damaged case: {label}")


def _copy_data(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "teams": [list(t) for t in data["teams"]],
        "blocks": [list(b) for b in data["blocks"]],
    }


def run_damage_tests(data: dict[str, Any], n4: int, n7: int, seed: int = 20261220) -> dict[str, int]:
    rng = random.Random(seed)
    v = 4 * n4 + 7 * n7
    team_of = {pt: ti for ti, t in enumerate(data["teams"]) for pt in t}

    structural_rejected = 0

    # 1. Missing block
    d = _copy_data(data)
    d["blocks"].pop(0)
    _expect_reject("missing_block", d, n4, n7)
    structural_rejected += 1

    # 2. Extra duplicate block
    d = _copy_data(data)
    d["blocks"].append(list(d["blocks"][0]))
    _expect_reject("extra_duplicate_block", d, n4, n7)
    structural_rejected += 1

    # 3. Replace one block with copy of another (preserves block count)
    d = _copy_data(data)
    d["blocks"][1] = list(reversed(d["blocks"][0]))
    _expect_reject("replaced_duplicate_block", d, n4, n7)
    structural_rejected += 1

    # 4. Wrong block sizes (3 and 5)
    d = _copy_data(data)
    d["blocks"][0] = d["blocks"][0][:3]
    _expect_reject("block_size_3", d, n4, n7)
    structural_rejected += 1

    d = _copy_data(data)
    extra_pt = next(p for p in range(v) if p not in d["blocks"][0])
    d["blocks"][0].append(extra_pt)
    _expect_reject("block_size_5", d, n4, n7)
    structural_rejected += 1

    # 5. Repeated point inside a block
    d = _copy_data(data)
    d["blocks"][0][3] = d["blocks"][0][0]
    _expect_reject("repeated_point_in_block", d, n4, n7)
    structural_rejected += 1

    # 6. Out-of-range point and boolean/float point
    d = _copy_data(data)
    d["blocks"][0][0] = v
    _expect_reject("out_of_range_point", d, n4, n7)
    structural_rejected += 1

    d = _copy_data(data)
    d["blocks"][0][0] = True if d["blocks"][0][0] == 1 else False
    _expect_reject("boolean_point", d, n4, n7)
    structural_rejected += 1

    d = _copy_data(data)
    d["blocks"][0][0] = float(d["blocks"][0][0])
    _expect_reject("float_point", d, n4, n7)
    structural_rejected += 1

    # 7. Within-team pair introduced in a block
    d = _copy_data(data)
    p0 = d["blocks"][0][0]
    mate = next(x for x in data["teams"][team_of[p0]] if x != p0)
    d["blocks"][0][1] = mate
    _expect_reject("within_team_pair_in_block", d, n4, n7)
    structural_rejected += 1

    # 8. Corrupted team partition (swap two points across teams)
    d = _copy_data(data)
    d["teams"][0][0], d["teams"][-1][0] = d["teams"][-1][0], d["teams"][0][0]
    _expect_reject("swapped_team_membership", d, n4, n7)
    structural_rejected += 1

    # 9. Extra fresh 4-team block
    d = _copy_data(data)
    d["blocks"].append([data["teams"][0][0], data["teams"][1][0], data["teams"][2][0], data["teams"][3][0]])
    _expect_reject("extra_valid_looking_block", d, n4, n7)
    structural_rejected += 1

    # 10. 25 degree-preserving, team-distinct 2-block swaps
    orig_degrees = Counter(p for b in data["blocks"] for p in b)
    block_teams = [frozenset(team_of[p] for p in b) for b in data["blocks"]]
    n_blocks = len(data["blocks"])

    swaps2_rejected = 0
    attempts = 0
    while swaps2_rejected < 25 and attempts < 5000:
        attempts += 1
        i, j = rng.sample(range(n_blocks), 2)
        if block_teams[i] & block_teams[j]:
            continue
        d = _copy_data(data)
        pos_i = rng.randrange(4)
        pos_j = rng.randrange(4)
        d["blocks"][i][pos_i], d["blocks"][j][pos_j] = (
            d["blocks"][j][pos_j],
            d["blocks"][i][pos_i],
        )
        # Confirm the damaged copy preserves degrees, block count, and 4 distinct teams per block.
        assert Counter(p for b in d["blocks"] for p in b) == orig_degrees
        assert len({team_of[p] for p in d["blocks"][i]}) == 4
        assert len({team_of[p] for p in d["blocks"][j]}) == 4
        _expect_reject(f"deg_preserving_2swap_{swaps2_rejected}", d, n4, n7)
        swaps2_rejected += 1
    if swaps2_rejected < 25:
        raise AssertionError(f"Only found {swaps2_rejected} disjoint 2-block swaps.")

    # 11. 10 degree-preserving, team-distinct 3-block cyclic swaps
    swaps3_rejected = 0
    tried_pairs: set[tuple[int, int]] = set()
    attempts = 0
    while swaps3_rejected < 10 and attempts < 5000:
        attempts += 1
        i, j = rng.sample(range(n_blocks), 2)
        if i > j:
            i, j = j, i
        if (i, j) in tried_pairs or (block_teams[i] & block_teams[j]):
            continue
        tried_pairs.add((i, j))
        used_teams = block_teams[i] | block_teams[j]
        candidates_k = [k for k in range(n_blocks) if not (block_teams[k] & used_teams)]
        if not candidates_k:
            continue
        k = rng.choice(candidates_k)
        d = _copy_data(data)
        pi, pj, pk = rng.randrange(4), rng.randrange(4), rng.randrange(4)
        a, b, c = d["blocks"][i][pi], d["blocks"][j][pj], d["blocks"][k][pk]
        d["blocks"][i][pi], d["blocks"][j][pj], d["blocks"][k][pk] = c, a, b
        assert Counter(p for blk in d["blocks"] for p in blk) == orig_degrees
        assert len({team_of[p] for p in d["blocks"][i]}) == 4
        assert len({team_of[p] for p in d["blocks"][j]}) == 4
        assert len({team_of[p] for p in d["blocks"][k]}) == 4
        _expect_reject(f"deg_preserving_3swap_{swaps3_rejected}", d, n4, n7)
        swaps3_rejected += 1
    if swaps3_rejected < 10:
        raise AssertionError(f"Only found {swaps3_rejected} disjoint 3-block swaps.")

    return {
        "structural_rejected": structural_rejected,
        "deg_preserving_2swaps_rejected": swaps2_rejected,
        "deg_preserving_3swaps_rejected": swaps3_rejected,
    }


def _canonicalize(data: dict[str, Any]) -> tuple[frozenset[frozenset[int]], frozenset[frozenset[int]]]:
    teams = frozenset(frozenset(t) for t in data["teams"])
    blocks = frozenset(frozenset(b) for b in data["blocks"])
    return teams, blocks


def _perm_order(perm: tuple[int, ...]) -> int:
    v = len(perm)
    cur = list(range(v))
    for k in range(1, v + 100):
        cur = [perm[x] for x in cur]
        if cur == list(range(v)):
            return k
    raise VerificationError("Permutation order did not terminate.")


def verify_algebraic_recipe(
    gen_path: Path,
    stored: dict[str, Any],
    expected_order: int,
    expected_group_kind: str,
    expected_num_bases: int,
) -> dict[str, Any]:
    """Independently audit the claimed permutation group and orbit development."""
    spec = importlib.util.spec_from_file_location(f"audit_{gen_path.stem}", gen_path)
    if spec is None or spec.loader is None:
        raise VerificationError(f"Could not load {gen_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    teams, perms_raw = mod.action()
    bases = mod.BASES
    v = sum(len(t) for t in teams)
    identity = tuple(range(v))

    perms = [tuple(p) for p in perms_raw]
    perm_set = set(perms)
    if len(perms) != expected_order or len(perm_set) != expected_order:
        raise VerificationError(
            f"{gen_path.name}: expected {expected_order} distinct permutations, got {len(perm_set)}."
        )
    for p in perms:
        if len(p) != v or set(p) != set(range(v)):
            raise VerificationError(f"{gen_path.name}: non-bijection in action().")
    if identity not in perm_set:
        raise VerificationError(f"{gen_path.name}: identity permutation missing.")

    # Closure under composition and inverses.
    abelian = True
    for p in perms:
        for q in perms:
            pq = tuple(p[q[x]] for x in range(v))
            qp = tuple(q[p[x]] for x in range(v))
            if pq not in perm_set:
                raise VerificationError(f"{gen_path.name}: permutation set not closed under composition.")
            if pq != qp:
                abelian = False

    order_dist = Counter(_perm_order(p) for p in perms)
    if expected_group_kind == "SL(2,3)":
        # SL(2,3) is the unique group of order 24 with element order distribution {1:1, 2:1, 3:8, 4:6, 6:8}.
        if abelian or dict(order_dist) != {1: 1, 2: 1, 3: 8, 4: 6, 6: 8}:
            raise VerificationError(
                f"{gen_path.name}: group order distribution {dict(order_dist)} is not SL(2,3)."
            )
    elif expected_group_kind == "C12":
        if not abelian or dict(order_dist) != {1: 1, 2: 1, 3: 2, 4: 2, 6: 2, 12: 4}:
            raise VerificationError(
                f"{gen_path.name}: group order distribution {dict(order_dist)} is not C12."
            )
    elif expected_group_kind == "AGL_21":
        # Non-abelian Frobenius group C7 : C3 is the unique non-abelian group of order 21.
        if abelian or dict(order_dist) != {1: 1, 3: 14, 7: 6}:
            raise VerificationError(
                f"{gen_path.name}: group order distribution {dict(order_dist)} is not C7 : C3."
            )
    else:
        raise ValueError(f"Unknown expected_group_kind: {expected_group_kind}")

    # Partition preservation.
    team_sets = {frozenset(t) for t in teams}
    for p in perms:
        for t in team_sets:
            if frozenset(p[x] for x in t) not in team_sets:
                raise VerificationError(f"{gen_path.name}: action does not preserve team partition.")

    # Base block count, disjoint orbits, exact match with stored design.
    if len(bases) != expected_num_bases:
        raise VerificationError(
            f"{gen_path.name}: expected {expected_num_bases} base blocks, found {len(bases)}."
        )
    developed: set[frozenset[int]] = set()
    orbit_sizes: Counter[int] = Counter()
    for base in bases:
        if len(set(base)) != 4:
            raise VerificationError(f"{gen_path.name}: invalid base block {base}.")
        orb = {frozenset(p[x] for x in base) for p in perms}
        if developed & orb:
            raise VerificationError(f"{gen_path.name}: overlapping block orbits for base {base}.")
        developed |= orb
        orbit_sizes[len(orb)] += 1

    stored_teams, stored_blocks = _canonicalize(stored)
    if team_sets != stored_teams or developed != stored_blocks:
        raise VerificationError(f"{gen_path.name}: developed design differs from stored JSON.")

    return {
        "group_order": len(perm_set),
        "group_kind": expected_group_kind,
        "abelian": abelian,
        "element_orders": dict(sorted(order_dist.items())),
        "base_blocks": len(bases),
        "orbit_length_counts": dict(sorted(orbit_sizes.items())),
        "developed_blocks": len(developed),
    }


def check_case(
    project_dir: Path,
    stem: str,
    n4: int,
    n7: int,
    expected_order: int,
    expected_group_kind: str,
    expected_num_bases: int,
) -> dict[str, Any]:
    json_path = project_dir / f"{stem}.json"
    gen_path = project_dir / f"{stem}.py"

    stored = json.loads(json_path.read_text(encoding="utf-8"))
    stored_stats = verify_4gdd(stored, n4, n7, require_canonical_labels=True)
    relabel_passed = run_relabeling_tests(stored, n4, n7)
    damage_stats = run_damage_tests(stored, n4, n7)

    # Regenerate in an isolated temporary directory so the generator cannot read stored JSONs.
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        # Copy only the standalone generator script into the isolated temp dir.
        isolated_script = tmp_path / gen_path.name
        isolated_script.write_text(gen_path.read_text(encoding="utf-8"), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-B", str(isolated_script)],
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0:
            raise VerificationError(
                f"Standalone generator {gen_path.name} failed (rc={proc.returncode}): {proc.stderr}"
            )
        regen = json.loads(proc.stdout)
        algebra_stats = verify_algebraic_recipe(
            isolated_script,
            stored,
            expected_order=expected_order,
            expected_group_kind=expected_group_kind,
            expected_num_bases=expected_num_bases,
        )

    regen_stats = verify_4gdd(regen, n4, n7, require_canonical_labels=True)
    exact_set_match = _canonicalize(stored) == _canonicalize(regen)
    exact_json_match = stored == regen
    if not exact_set_match:
        raise VerificationError(
            f"Regenerated design from {gen_path.name} does not match stored {json_path.name}."
        )

    return {
        "stem": stem,
        "type": f"4^{n4} 7^{n7}",
        "stored_stats": stored_stats,
        "regen_stats": regen_stats,
        "algebra_audit": algebra_stats,
        "exact_set_match_with_regen": exact_set_match,
        "exact_json_match_with_regen": exact_json_match,
        "relabeling_tests_passed": relabel_passed,
        "damage_tests": damage_stats,
        "status": "PASS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Independent verifier for 4-GDDs of type 4^a 7^b.")
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory containing mixed_*.json and mixed_*.py files.",
    )
    args = parser.parse_args()

    cases = [
        ("mixed_12_4", 12, 4, 24, "SL(2,3)", 21),
        ("mixed_5_8", 5, 8, 12, "C12", 41),
        ("mixed_11_5", 11, 5, 21, "AGL_21", 33),
    ]
    results = []
    for stem, n4, n7, order, gkind, nbases in cases:
        res = check_case(args.dir, stem, n4, n7, order, gkind, nbases)
        results.append(res)
        print(json.dumps(res, indent=2))

    print("\nALL THREE CASES PASSED INDEPENDENT VERIFICATION.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
