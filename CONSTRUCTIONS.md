# Three explicit group divisible designs with block size four

Each row below gives a separate existence result. The notation 4^t 7^s means t groups of size four and s groups of size seven. The groups partition the integers from 0 through v−1. Each block is a four-element set. A pair in the same group belongs to zero blocks, and a pair in different groups belongs to one block.

| Type | v | File stem | Base blocks | All blocks | Cross-group pairs | Within-group pairs |
|---|---:|---|---:|---:|---:|---:|
| 4^12 7^4 | 76 | mixed_12_4 | 21 | 449 | 2694 | 156 |
| 4^5 7^8 | 76 | mixed_5_8 | 41 | 442 | 2652 | 198 |
| 4^11 7^5 | 79 | mixed_11_5 | 33 | 485 | 2910 | 171 |

These types appear as possible exceptions in Theorem 4.1 of Abel, Britz, Bunjamin and Combe, [Group divisible designs with block size 4 and group sizes 4 and 7](https://doi.org/10.1002/jcd.21932) ([preprint, page 14](https://arxiv.org/pdf/2309.12823v4#page=14)). The constructions address existence for the indicated parameters only.

## Reproduce each design

Use Python 3.9 or newer with the standard library. Each construction file contains its own base blocks and group action. Running it without arguments prints the whole design as JSON. Supplying the corresponding JSON file compares the construction with that file. The arrays named `teams` and `blocks` give the partition and complete list of four-sets.

```text
python mixed_12_4.py mixed_12_4.json
python verify.py 12 4 mixed_12_4.json --test

python mixed_5_8.py mixed_5_8.json
python verify.py 5 8 mixed_5_8.json --test

python mixed_11_5.py mixed_11_5.json
python verify.py 11 5 mixed_11_5.json --test
```

The verifier reads only the supplied type and JSON. It checks the partition, labels, block sizes and distinctness, counts every unordered pair and reconstructs each group from the missing pairs. For a point in a group of size g, the blocks through it must partition the other v−g points outside that group into triples. Its degree must therefore be (v−g)/3. The test option checks the same conditions after permuting the labels and tries damaged inputs, including exchanges that preserve all degrees.

## Why the shorter lists suffice

For each base block, take the set of all its images under the listed permutations. Count repeated images of the same block once. The orbit lengths for the three constructions are as follows.

| File | Permutation group | Blocks by orbit length | Pair orbits between groups |
|---|---|---|---:|
| mixed_12_4 | SL(2,3) acting by left multiplication and on four lines | 1 + 2×8 + 18×24 | 113 |
| mixed_5_8 | Simultaneous shifts of nine cycles | 1 + 2 + 3 + 4 + 2×6 + 35×12 | 234 |
| mixed_11_5 | Affine maps on seven residues with multipliers 1, 2, 4 and accompanying cycles | 1 + 5×3 + 7×7 + 20×21 | 170 |

There is a second way to check the pair counts. Every permutation preserves the partition. Fix a base block B and a cross-group pair orbit P. Let m be the number of pairs of B in P and let L be the number of distinct images of B. Across those images the pairs in P occur equally often by transitivity, with total multiplicity mL. Thus if m is positive, the block orbit covers P exactly once precisely when mL equals the size of P.

The program `orbits.py` checks closure of each permutation group, preservation of the partition, and this equality for each positive m. It rejects within-group pairs and requires every cross-group pair orbit to occur for exactly one base block. Run it separately on a file stem, for example `python orbits.py mixed_11_5`. Both verification methods are finite and require no search.
