# exact-set-cover

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/WangM523/exact-set-cover/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/WangM523/exact-set-cover/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Entry for the make.fun bounty "Exact Set Cover Benchmark (Python)": `main.py` (Python 3.13, standard library only) reads a batch of set-cover instances from `/input/<id>.in` and writes the exact minimum number of subsets covering each universe (or `-1` when impossible), one integer per line, to `/output/<id>.out`.

## How it works

Subsets are Python int bitmasks. Empty, duplicate and dominated subsets are dropped; a greedy cover gives an upper bound. A fractional-packing lower bound comes from element weights built by water-filling (raise all active weights uniformly until a subset becomes tight, then freeze its elements), so every subset has total weight at most 1 and any cover needs at least the total weight in subsets. From that bound upward, a depth-first decision search branches on the uncovered element contained in the fewest subsets, including one candidate subset and forbidding the candidates already tried, with pruning by uncovered count, uncovered weight, two greedy packing bounds, per-candidate minimum gain/weight, and a memo of failed states.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
