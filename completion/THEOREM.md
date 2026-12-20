# Completing the existence theorem for 4-GDDs with group sizes four and seven

**Theorem.** Let $t,s$ be nonnegative integers with $t+s\equiv 1\pmod 3$, $s\equiv 0$ or $1\pmod 4$, and $\max(t,s)\ge 4$. Then there exists an index-one 4-GDD of type $4^t7^s$.

The points are partitioned into $t$ groups of four and $s$ groups of seven. A block is a set of four points. A pair occurs in one block if its points belong to different groups and in zero blocks otherwise. There is no requirement to arrange the blocks into rounds.

## Proof

Abel, Britz, Bunjamin and Combe, [*Group divisible designs with block size 4 and group sizes 4 and 7*](https://doi.org/10.1002/jcd.21932), *Journal of Combinatorial Designs* **32** (2024), 328-346, Theorem 4.1, prove this statement outside fourteen possible exceptions. See also [arXiv v4, page 14](https://arxiv.org/pdf/2309.12823v4#page=14) and Lemma 3.8 with Tables 1 and 2 on pages 8-10.

The cases $(12,4),(5,8),(11,5)$ have [previously released constructions](https://github.com/cbnnexus/gdd-block-size-four-4-7/tree/885138ddd144483f93d9c6fa9fdadbfe36d9d053), with 449, 442 and 485 blocks respectively. The table below gives the other eleven cases. Each key `mixed_t_s` in [schedules.json](schedules.json) contains a full partition (`teams`) and block list (`blocks`) on the integers from zero through $v-1$, where $v=4t+7s$.

| $v$ | $(t,s)$ | Degree in groups of 4, 7 | Blocks | Pairs covered | Pairs absent |
|---:|---:|---:|---:|---:|---:|
| 100 | (11,8) | 32, 31 | 786 | 4716 | 234 |
| 103 | (17,5) | 33, 32 | 841 | 5046 | 207 |
| 103 | (10,9) | 33, 32 | 834 | 5004 | 249 |
| 103 | (3,13) | 33, 32 | 827 | 4962 | 291 |
| 115 | (20,5) | 37, 36 | 1055 | 6330 | 225 |
| 124 | (3,16) | 40, 39 | 1212 | 7272 | 354 |
| 127 | (9,13) | 41, 40 | 1279 | 7674 | 327 |
| 127 | (2,17) | 41, 40 | 1272 | 7632 | 369 |
| 139 | (19,9) | 45, 44 | 1548 | 9288 | 303 |
| 139 | (12,13) | 45, 44 | 1541 | 9246 | 345 |
| 139 | (5,17) | 45, 44 | 1534 | 9204 | 387 |

The finite step is an exhaustive check of the supplied lists. For each row, check the partition and sizes, then initialize a counter at zero for each unordered pair. For each block check that it contains four distinct points and has not appeared before, then increment its six pair counters. Compare **each** counter with the indicator that the two group indices differ. This succeeds for all fourteen lists. In particular the absent pairs are precisely the $6t+21s$ pairs inside groups. A point in a group of size $g$ occurs in $(v-g)/3$ blocks because those blocks partition its external neighbors into triples. The replay below checks this too. These fourteen cases exhaust the cited list, completing the proof.

## Compact constructions

A base block represents all its distinct images under the specified permutations. For a cycle of length $d$, a shift by $h$ sends position $i$ to $i+h$ modulo $d$. All cycles in the same development shift simultaneously.

**100 points.** [mixed_11_8.py](mixed_11_8.py) gives 44 bases and the partition. On labels $7j+i<84$ with $0\le i<7$, send $i$ to $2^r i+h$ modulo seven and apply $(0\ 1\ 2)(4\ 5\ 6)(7\ 8\ 9)$ to $j$ to the power $r$. Shift labels 84 through 95 by $4r$, fix 96, and shift 97 through 99 by $r$. Use $0\le r<3$ and $0\le h<7$. The orbit lengths give $1+5\cdot3+2\cdot7+36\cdot21=786$ blocks.

**115 points.** [mixed_20_5.py](mixed_20_5.py) first constructs type $4^{14}\,7^4\,31^1$ using 49 bases. On the first 84 labels use the same formula with layer cycles $(0\ 1\ 2)(4\ 5\ 6)(8\ 9\ 10)$. Shift each successive triple on 84 through 113 by $r$, fixing 114. Inside the group of 31 use 13 bases with cycles of lengths 6, 6, 6, 6, 3, 3, 1 to construct type $4^6 7^1$. The outer 987 and inner 68 blocks cover disjoint sets of pairs.

**The other nine cases.** [develop.py](develop.py) records every base in `OUTER` and `FILL`. Put aside the last $h$ points as a set $H$. Each of $m$ groups of seven contains six points outside $H$ and one of the first $m$ points in $H$, in order. The outer blocks cover all required pairs having at least one endpoint outside $H$. They contain at most one point of $H$.

| $(t,s)$ | Outer action | Outer bases | $h$ | $m$ | Outer blocks | Inner blocks including splits |
|---:|:---|---:|---:|---:|---:|---:|
| (17,5) | cyclic 12 | 67 | 31 | 4 | 772 | 69 |
| (10,9) | cyclic 12 | 65 | 31 | 8 | 764 | 70 |
| (3,13) | $C_3\times C_6$ | 48 | 31 | 12 | 756 | 71 |
| (3,16) | cyclic 24 | 48 | 28 | 16 | 1152 | 60 |
| (9,13) | cyclic 24 | 51 | 31 | 12 | 1208 | 71 |
| (2,17) | cyclic 24 | 50 | 31 | 16 | 1200 | 72 |
| (19,9) | cyclic 24 | 60 | 43 | 8 | 1408 | 140 |
| (12,13) | cyclic 24 | 59 | 43 | 12 | 1400 | 141 |
| (5,17) | cyclic 24 | 58 | 43 | 16 | 1392 | 142 |

For the cyclic cases, the first four entries in each `OUTER` row give the period, the number of full cycles forming groups of four, the batch sizes of the groups of seven, and the remaining cycle lengths. All cycles outside $H$ have full period. Within $H$ use one cycle per batch, then the remaining lengths. Groups of four are residue classes within a full cycle, except that (17,5) uses residue classes modulo six within each consecutive pair of cycles. A batch of size $b$ uses the next $6b$ outside points grouped by residue modulo $b$, each extended by its point in $H$.

For (3,13), use four copies of $C_3\times C_6$, labeled $18k+6i+j$. Translate each by $(a,b)$. In copy $k$ group by the corresponding form $i,j-i,j,j+i$ modulo three, attaching the point of the corresponding triple in 72 through 83. Translate that triple by the form evaluated at $(a,b)$. Translate each of the two nine-point arrays starting at 84 and 93 by $(a,b)$ modulo three in both coordinates, fixing 102.

On $H$ develop one of three smaller designs of types $4^7$, $4^6 7^1$, $4^9 7^1$ for $h=28,31,43$ respectively, using 8, 13, 16 bases. In local coordinates the $n$ groups of four are columns $i,i+n,i+2n,i+3n$. Relabel each column consecutively so that the first $m/4$ columns use precisely the $m$ points attached to outside groups. Add each of those columns as a single block. This supplies its six missing pairs, all required since those four points now belong to different groups. Keep all remaining columns and any group of seven intact. Thus every pair in $H$ has the required count, and the outer pairs are unchanged.

## Replay

Use Python 3.9 or later with the standard library. Run the first command for the eleven stored schedules. For example, `python develop.py 17 5` prints the entire (17,5) design. Running either affine construction script without arguments prints its design. To include the three earlier files, use the second command with the path to a checkout of the pinned release containing the original JSON bytes. The third command checks the compact constructions by pair orbits.

```text
python replay.py --test
python replay.py --earlier PATH_TO_EARLIER_RELEASE --test
python orbits.py
```

[replay.py](replay.py) compares the regenerated schedules with the full lists and checks the earlier file hashes when supplied. [verify.py](verify.py) checks each pair, reconstructs groups from missing pairs and checks degrees. Its tests include label permutations and swaps that preserve every degree. The eleven schedules contain 12,729 blocks. Including the earlier three gives 14,105 blocks and 88,446 unordered pairs to check, including pairs within groups.

For the supplementary [orbit check](orbits.py), if a base block contains $q>0$ pairs from a pair orbit $P$ and has $L$ distinct images, it contributes $qL$ incidences in $P$, equally distributed by transitivity. The test requires $qL=|P|$ and exactly one contributing base for each required orbit. For the two-part constructions the actions are checked separately, since the outer permutation need not preserve the partition inside $H$.

