# Sliding 15-Puzzle Blitz — fastest solver

[![make.fun bounty](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/himiiiuuu/sliding-15-puzzle-01/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/himiiiuuu/sliding-15-puzzle-01/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact fewest-moves solver for the 4x4 sliding puzzle, one answer line
per board in the input file.

Method: bucket A* in (f, -g) order guided by the maximum of four
disjoint additive pattern-database partitions (5-5-5 tiles, blank-min).
Group tables ship precomputed as zlib+base64 text in `tables.txt`
(delta over group Manhattan, halved) and unpack once per run; the
search proves optimality, accepting the goal only when popped.
`main.py` is standard-library Python 3.13, reading
`MAKEFUN_INPUT_DIR` (default `/input`) and writing
`MAKEFUN_OUTPUT_DIR` (default `/output`).
