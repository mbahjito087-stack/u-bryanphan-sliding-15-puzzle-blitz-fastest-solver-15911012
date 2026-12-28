# u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/mbahjito087-stack/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/mbahjito087-stack/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact fastest solver for the 4x4 sliding 15-puzzle: for each board in the
input file it prints the proven minimum number of single-tile slides.

The search is A* guided by additive disjoint pattern databases. The fifteen
tiles are split into three disjoint groups of five; for each group a table
built beforehand (kept deflated and base64-encoded in `tables.txt`) gives the
fewest slides of that group's own tiles needed to bring them home, ignoring
where the blank and the other tiles are. Every slide moves a tile of exactly
one group, so the three table values add up to a lower bound that never
overshoots. Reading the same tables through the board's transpose symmetry
gives a second partition bound for free, and the search uses the larger of
the two. The bound is consistent, so the first time A* reaches the solved
board its distance is proven optimal.

## Run it

```sh
python3 main.py
```

The program reads the single `/input/<id>.in` file (1 to 14 boards, four
lines each) and writes one answer per board to `/output/<id>.out`.

---

<sub>Entered on [make.fun](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)</sub>
