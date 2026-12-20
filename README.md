# Three ways for 76 or 79 people to meet in groups of four

Can everyone meet every person outside their team exactly once, with no teammates at the same table? **Yes, for each of the three team lists below.** Each schedule gives the full set of four-person meetings. You can read the schedules directly or reproduce them from short lists of starting blocks.

| People | Teams of 4 | Teams of 7 | Meetings | Full schedule | Construction |
|---:|---:|---:|---:|---|---|
| 76 | 12 | 4 | 449 | [4¹² 7⁴](mixed_12_4.json) | [21 starting blocks](mixed_12_4.py) |
| 76 | 5 | 8 | 442 | [4⁵ 7⁸](mixed_5_8.json) | [41 starting blocks](mixed_5_8.py) |
| 79 | 11 | 5 | 485 | [4¹¹ 7⁵](mixed_11_5.json) | [33 starting blocks](mixed_11_5.py) |

In each file, `teams` partitions the people, numbered from 0, and `blocks` lists the meetings. For example, the first schedule puts 0, 15, 24 and 39 on one team. Person 0 meets 1, 8 and 66 at the first listed table and never sits with 15, 24 or 39. Each meeting introduces six pairs. All 449 meetings together cover exactly 2,694 pairs across teams.

## Mathematical statement

An index-one group divisible design with block size four exists for each type $4^{12}7^4$, $4^5 7^8$ and $4^{11}7^5$. In type $4^t 7^s$, the groups are $t$ teams of four and $s$ teams of seven. Each four-element block meets each group at most once. Each pair of points from different groups lies in exactly one block.

These three types appear as possible exceptions in [Theorem 4.1, page 14 of arXiv:2309.12823v4](https://arxiv.org/pdf/2309.12823v4#page=14) (checked 20 December 2026). See R. J. R. Abel, T. Britz, Y. A. Bunjamin and D. Combe, [Group divisible designs with block size 4 and group sizes 4 and 7](https://doi.org/10.1002/jcd.21932), *Journal of Combinatorial Designs* **32**(6) (2024), 328–346.

## Check the schedules

Use Python 3.9 or later with the standard library. From the repository directory, run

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

[SHA256SUMS.txt](SHA256SUMS.txt) lists the SHA-256 hashes of the other 12 files. To preserve the original line endings and check the exact bytes with GNU Coreutils, use

```sh
git clone -c core.autocrlf=false https://github.com/cbnnexus/gdd-block-size-four-4-7.git
cd gdd-block-size-four-4-7
sha256sum -c SHA256SUMS.txt
```

## Scope and credit

The schedules establish existence for these three types only. They give no classification, uniqueness result or arrangement into simultaneous rounds. The checks are computational. The constructions have not undergone human peer review or formal proof-assistant verification. A literature search found no earlier examples for these parameters, but paywalled, unindexed or unpublished work may exist. We make no priority claim.

**Christopher Nelson** · Multitude Observatory - Multipass AI LLC

[ORCID 0009-0008-1359-2574](https://orcid.org/0009-0008-1359-2574) · support@multipassai.com

Multitude ran autonomous AI sessions for this work. GPT found the constructions. Gemini wrote an independent checker from the definition and verified all three schedules.

[MIT License](LICENSE)
