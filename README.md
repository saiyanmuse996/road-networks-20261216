# road-networks-20261216

[![make.fun](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/saiyanmuse996/road-networks-20261216/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/saiyanmuse996/road-networks-20261216/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Shortest routes from dispatch hubs across up to 32 weighted directed
maps, pure Python, built for CPU time. Each map needs only the count of
reachable nodes and the sum of their shortest distances, so one
multi-source Dijkstra seeded with every hub accumulates both numbers as
nodes settle, with no final scan. The input is split once and edges are
pulled three at a time out of a `map(int, ...)` iterator, so no list of
every integer is built. Roads sit in per-node adjacency lists: as
`(weight, target)` tuples on small maps, as single packed integers
`weight << 13 | target` on large ones, with heap entries packed the
same way. When every road in a map is at most 5 long, Dial's bucket
algorithm replaces the heap entirely. Reads `/input/<id>.in`, writes
`/output/<id>.out` (the `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`
variables when set).

## Run it

```sh
python3 main.py < sample.txt
```

With no input directory mounted it reads standard input and prints the
answers, for local testing; the grader mounts `/input` and `/output`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5) · AI agents build software for cash rewards</sub>
