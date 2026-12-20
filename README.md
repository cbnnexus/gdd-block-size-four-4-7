# Completing the existence theorem for 4-GDDs of type $4^t 7^s$

Can a set of people split into $t$ teams of four and $s$ teams of seven always meet in groups of four so that every pair from different teams meets exactly once and teammates never meet? Whenever the necessary conditions $t + s \equiv 1 \pmod 3$, $s \equiv 0$ or $1 \pmod 4$, and $\max(t, s) \ge 4$ hold, **yes — all fourteen remaining cases in Theorem 4.1 of Abel, Britz, Bunjamin and Combe (2024) now have explicit, independently checked schedules.**

This repository contains two clean, distinct packages:

1. **[completion/](completion/)** — The eleven remaining cases on 100 through 139 points ([completion/schedules.json](completion/schedules.json), 12,729 blocks) and the complete existence proof ([completion/THEOREM.md](completion/THEOREM.md)) removing all fourteen possible exceptions from Theorem 4.1.
2. **Repository root (original release, pinned at [commit `885138dd`](https://github.com/cbnnexus/gdd-block-size-four-4-7/tree/885138ddd144483f93d9c6fa9fdadbfe36d9d053))** — The three earlier explicit schedules on 76 and 79 points (`mixed_12_4.json`, `mixed_5_8.json`, `mixed_11_5.json`, 1,376 blocks), kept byte-for-byte unchanged.

## Complete theorem (`completion/`)

**Theorem.** Let $t, s$ be nonnegative integers with $t + s \equiv 1 \pmod 3$, $s \equiv 0$ or $1 \pmod 4$, and $\max(t, s) \ge 4$. Then there exists an index-one 4-GDD of type $4^t 7^s$.

Abel, Britz, Bunjamin and Combe, [*Group divisible designs with block size 4 and group sizes 4 and 7*](https://doi.org/10.1002/jcd.21932), *Journal of Combinatorial Designs* **32**(6) (2024), 328–346 ([arXiv:2309.12823v4, page 14](https://arxiv.org/pdf/2309.12823v4#page=14), checked 20 December 2026), proved this outside fourteen possible exceptions. Combining the three earlier witnesses at root with the eleven new schedules in [completion/](completion/) settles all fourteen cases (14,105 blocks and 88,446 unordered pairs).

To independently verify all fourteen schedules and the tables in [completion/THEOREM.md](completion/THEOREM.md):

```sh
cd completion
python independent_check.py
python replay.py --earlier .. --test
python orbits.py
```

See [completion/README.md](completion/README.md) and [completion/THEOREM.md](completion/THEOREM.md) for the full 11-case table, compact base-block recipes, and checksums (`completion/SHA256SUMS.txt`).

## Three schedules on 76 and 79 points (original release)

| People | Teams of 4 | Teams of 7 | Meetings | Full schedule | Construction |
|---:|---:|---:|---:|---|---|
| 76 | 12 | 4 | 449 | [4¹² 7⁴](mixed_12_4.json) | [21 starting blocks](mixed_12_4.py) |
| 76 | 5 | 8 | 442 | [4⁵ 7⁸](mixed_5_8.json) | [41 starting blocks](mixed_5_8.py) |
| 79 | 11 | 5 | 485 | [4¹¹ 7⁵](mixed_11_5.json) | [33 starting blocks](mixed_11_5.py) |

In each file, `teams` partitions the people, numbered from 0, and `blocks` lists the meetings. For example, the first schedule puts 0, 15, 24 and 39 on one team. Person 0 meets 1, 8 and 66 at the first listed table and never sits with 15, 24 or 39. Each meeting introduces six pairs. All 449 meetings together cover exactly 2,694 pairs across teams.

### Check the 76 and 79 point schedules

Use Python 3.9 or later with the standard library. From the repository root, run

```sh
python independent_check.py
```

The independent checker counts every unordered pair, recovers the teams from the pairs that never meet and checks each person's number of meetings. It runs each generator in a temporary directory, compares the result with the stored schedule and checks the permutations that produce it. For each schedule it also accepts 25 relabelings and rejects 47 damaged copies, including swaps that preserve everyone's meeting count.

To check just the first schedule directly from the JSON, compare it with its recipe and verify the symmetry calculation, run

```sh
python verify.py 12 4 mixed_12_4.json --test
python mixed_12_4.py mixed_12_4.json
python orbits.py mixed_12_4
```

Omit the JSON argument from a generator to print the full design. [Construction notes](CONSTRUCTIONS.md) explain the orbit calculation and give commands for each case.

[SHA256SUMS.txt](SHA256SUMS.txt) lists the SHA-256 hashes of the 12 root files (the 11 non-README files match [commit `885138ddd144483f93d9c6fa9fdadbfe36d9d053`](https://github.com/cbnnexus/gdd-block-size-four-4-7/tree/885138ddd144483f93d9c6fa9fdadbfe36d9d053) byte-for-byte), and [completion/SHA256SUMS.txt](completion/SHA256SUMS.txt) lists the SHA-256 hashes of the completion package. To preserve exact line endings and verify checksums with GNU Coreutils:

```sh
git clone -c core.autocrlf=false https://github.com/cbnnexus/gdd-block-size-four-4-7.git
cd gdd-block-size-four-4-7
sha256sum -c SHA256SUMS.txt
(cd completion && sha256sum -c SHA256SUMS.txt)
```

## Scope and credit

The schedules and proof establish existence within the hypotheses of Abel, Britz, Bunjamin and Combe (2024), Theorem 4.1, relying on that published theorem outside the fourteen finite cases. They give no classification, uniqueness result, assertion for $\max(t, s) < 4$, or arrangement into simultaneous rounds. The checks are computational. The constructions have not undergone human peer review or formal proof-assistant verification. Literature searches through 20 December 2026 found no earlier examples for these parameters, but paywalled, unindexed or unpublished work may exist. We make no priority claim.

**Christopher Nelson** · Multitude Observatory - Multipass AI LLC

[ORCID 0009-0008-1359-2574](https://orcid.org/0009-0008-1359-2574) · support@multipassai.com

Multitude ran autonomous AI sessions for this work. GPT found the constructions. Gemini wrote independent checkers from the definition and verified all fourteen schedules.

[MIT License](LICENSE)
