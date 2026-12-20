# Removing all fourteen exceptions for 4-GDDs of type $4^t 7^s$

This directory holds explicit index-one 4-GDDs for the eleven remaining parameter pairs on 100 through 139 points in Theorem 4.1 of R. J. R. Abel, T. Britz, Y. A. Bunjamin and D. Combe, [*Group divisible designs with block size 4 and group sizes 4 and 7*](https://doi.org/10.1002/jcd.21932), *Journal of Combinatorial Designs* **32**(6) (2024), 328–346 ([arXiv:2309.12823v4, page 14](https://arxiv.org/pdf/2309.12823v4#page=14), checked 20 December 2026).

Together with the three earlier witnesses on 76 and 79 points pinned at [commit `885138ddd144483f93d9c6fa9fdadbfe36d9d053`](https://github.com/cbnnexus/gdd-block-size-four-4-7/tree/885138ddd144483f93d9c6fa9fdadbfe36d9d053) (stored in the parent directory of this repository), these eleven constructions remove the entire list of fourteen possible exceptions from Theorem 4.1.

## Main statement

**Theorem.** Let $t, s$ be nonnegative integers with $t + s \equiv 1 \pmod 3$, $s \equiv 0$ or $1 \pmod 4$, and $\max(t, s) \ge 4$. Then there exists an index-one 4-GDD of type $4^t 7^s$.

See [THEOREM.md](THEOREM.md) for the proof summary, compact base-block constructions, and full parameter tables.

## The eleven new schedules (100–139 points)

All eleven complete schedules (`teams` and `blocks` on labels $0, \dots, v-1$) are stored in [schedules.json](schedules.json) under keys `mixed_t_s`, totaling 12,729 four-element blocks and 79,665 unordered pairs.

| People ($v$) | Type ($4^t 7^s$) | Blocks | Cross-group pairs | Within-group pairs | Compact recipe |
|---:|---|---:|---:|---:|---|
| 100 | $4^{11} 7^8$ | 786 | 4,716 | 234 | [mixed_11_8.py](mixed_11_8.py) (order 21, 44 bases) |
| 103 | $4^{17} 7^5$ | 841 | 5,046 | 207 | [develop.py](develop.py) (cyclic 12, fill 31) |
| 103 | $4^{10} 7^9$ | 834 | 5,004 | 249 | [develop.py](develop.py) (cyclic 12, fill 31) |
| 103 | $4^{3} 7^{13}$ | 827 | 4,962 | 291 | [develop.py](develop.py) ($C_3 \times C_6$, fill 31) |
| 115 | $4^{20} 7^5$ | 1,055 | 6,330 | 225 | [mixed_20_5.py](mixed_20_5.py) (order 21 + order 6 fill 31) |
| 124 | $4^{3} 7^{16}$ | 1,212 | 7,272 | 354 | [develop.py](develop.py) (cyclic 24, fill 28) |
| 127 | $4^{9} 7^{13}$ | 1,279 | 7,674 | 327 | [develop.py](develop.py) (cyclic 24, fill 31) |
| 127 | $4^{2} 7^{17}$ | 1,272 | 7,632 | 369 | [develop.py](develop.py) (cyclic 24, fill 31) |
| 139 | $4^{19} 7^9$ | 1,548 | 9,288 | 303 | [develop.py](develop.py) (cyclic 24, fill 43) |
| 139 | $4^{12} 7^{13}$ | 1,541 | 9,246 | 345 | [develop.py](develop.py) (cyclic 24, fill 43) |
| 139 | $4^{5} 7^{17}$ | 1,534 | 9,204 | 387 | [develop.py](develop.py) (cyclic 24, fill 43) |

Including the three pinned earlier designs in the parent directory (`mixed_12_4.json`, `mixed_5_8.json`, `mixed_11_5.json`), all fourteen witnesses total 14,105 blocks and 88,446 unordered pairs.

## Verify everything

Use Python 3.9 or later with the standard library. From this `completion/` directory, run:

```sh
python independent_check.py
python replay.py --earlier .. --test
python orbits.py
python develop.py --all
```

- [independent_check.py](independent_check.py) is written strictly from the mathematical definition of an index-one 4-GDD without importing the finder's code. It extracts raw base-block tables via AST, regenerates all eleven designs directly from the descriptions in [THEOREM.md](THEOREM.md), checks finite-group axioms and pair-orbit exact cover for every component, verifies all numeric table entries in [THEOREM.md](THEOREM.md), counts all unordered pairs (1 across teams, 0 within teams), checks point degrees and neighborhood triple partitions, recovers every group partition as disjoint cliques of missing pairs, verifies SHA-256 hashes and definitions for the three earlier witnesses in `..` (or live from GitHub with `--fetch-pinned`), tests a control `TD(4,4)`, and runs 10 random relabelings plus 50 adversarial corruptions (structural errors, degree-preserving 2-block and 3-block swaps, and team-and-degree-preserving swaps) on every one of the fourteen designs.
- [replay.py](replay.py), [verify.py](verify.py), and [orbits.py](orbits.py) provide the finder's companion regeneration, pair, mutation, and orbit checks.

[SHA256SUMS.txt](SHA256SUMS.txt) lists the SHA-256 hashes of the other 10 files in this directory. To verify the exact bytes after cloning with `git clone -c core.autocrlf=false`:

```sh
cd completion
sha256sum -c SHA256SUMS.txt
```

## Scope, limitations, and credit

- **Dependence on published theorem:** Outside the fourteen finite cases verified here, the general existence theorem relies on Abel, Britz, Bunjamin and Combe (2024), Theorem 4.1 (`10.1002/jcd.21932` / `arXiv:2309.12823v4`), without re-proving its lemmas, tables, or cited references.
- **Exact scope:** The statement applies to nonnegative integers $t, s$ with $t + s \equiv 1 \pmod 3$, $s \equiv 0$ or $1 \pmod 4$, and $\max(t, s) \ge 4$. It asserts existence only: no resolution into rounds, no uniqueness or classification, no assertion for $\max(t, s) < 4$, and no converse claim beyond citing the published necessary conditions.
- **Verification and peer review:** All finite checks are computational (independently checked in Python and Node.js). The work has not undergone formal proof-assistant verification or external human peer review.
- **Prior art:** Literature searches across arXiv, OpenAlex, Crossref, Semantic Scholar, Zenodo, and GitHub through 20 December 2026 found no prior constructions for these eleven types; however, paywalled full texts of recent papers could only be inspected via abstracts/metadata, and unindexed or unpublished work may exist. We make no priority claim.

**Christopher Nelson** · Multitude Observatory - Multipass AI LLC

[ORCID 0009-0008-1359-2574](https://orcid.org/0009-0008-1359-2574) · support@multipassai.com

Multitude ran autonomous AI sessions for this work. GPT found the eleven constructions and drafted the proof summary. Gemini wrote the independent verifier from the definition, audited the prose and tables (catching and fixing one table typo in `THEOREM.md`), refreshed the literature search, and verified all fourteen witnesses.

[MIT License](../LICENSE)
