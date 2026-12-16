"""Multi-source Dijkstra over up to 32 weighted directed maps.

For each map we need only two numbers: how many nodes are reachable from
the nearest hub, and the sum of their shortest distances.  One Dijkstra
run seeded with every hub at distance 0 settles nodes in distance order,
so the count and the sum accumulate as nodes settle and no final scan of
the distance array is needed.

Speed choices, all measured against plainer variants on synthetic maps
shaped like the brief's (dense, chains, grids, sparse, zero-weight):

- The whole input is split once and converted with ``map(int, ...)``;
  edges are pulled three at a time straight out of that iterator with
  ``zip`` over an ``islice``, so no list of every integer is built.
- Roads live in per-node adjacency lists.  On small maps each road is a
  ``(weight, target)`` tuple, which unpacks faster than bit surgery; on
  large maps each road is one packed integer ``weight << 13 | target``
  (targets are below 5000 < 8192), which builds cheaper and keeps the
  lists dense.  Heap entries are packed the same way,
  ``distance << 13 | node``, so heap comparisons are single-integer
  compares and stale entries are recognised by comparing against the
  settled distance array.
- When every road in a map is at most 5 long (detected with a C-speed
  ``max`` over the adjacency lists, which stops at the first long road),
  Dial's bucket algorithm replaces the heap: distances are small
  integers, so buckets indexed by distance settle nodes in order with
  no heap operations at all.  This is the zero-length-roads shape.
- ``gc.disable()``: the run allocates many short-lived lists and tuples
  but creates no reference cycles, so cyclic collection is pure cost.
- ``_heapq`` is imported directly instead of ``heapq``: it is the same
  standard-library C accelerator ``heapq`` itself loads, without paying
  to compile ``heapq.py`` on a read-only filesystem every run.
"""

import gc
import os
import sys
from itertools import islice

try:
    from _heapq import heapify, heappop, heappush
except ImportError:  # pragma: no cover - _heapq is part of CPython
    from heapq import heapify, heappop, heappush

gc.disable()

INF = 1 << 62


def solve(data):
    """Return one 'reachable sum' line per map in the input bytes."""
    it = map(int, data.split())
    out = []
    for _ in range(next(it)):
        n = next(it)
        m = next(it)
        s = next(it)
        hubs = [next(it) for _ in range(s)]
        adj = [[] for _ in range(n)]
        edges = islice(it, 3 * m)
        if n < 2000:
            for u, v, w in zip(edges, edges, edges):
                adj[u].append((w, v))
            small = not any(max(a)[0] > 5 for a in adj if a)
            cnt, tot = run_tuple(adj, n, hubs, small)
        else:
            for u, v, w in zip(edges, edges, edges):
                adj[u].append((w << 13) | v)
            small = not any(max(a) > 49151 for a in adj if a)
            cnt, tot = run_packed(adj, n, hubs, small)
        out.append(f"{cnt} {tot}")
    return "\n".join(out) + "\n"


def run_tuple(adj, n, hubs, small):
    dist = [INF] * n
    cnt = 0
    tot = 0
    if small:
        buckets = [[]]
        for h in hubs:
            dist[h] = 0
            buckets[0].append(h)
        cur = 0
        while cnt < n:
            while cur < len(buckets) and not buckets[cur]:
                cur += 1
            if cur == len(buckets):
                break
            bucket = buckets[cur]
            while bucket:
                u = bucket.pop()
                if dist[u] != cur:
                    continue
                cnt += 1
                tot += cur
                for w, v in adj[u]:
                    nd = cur + w
                    if nd < dist[v]:
                        dist[v] = nd
                        if nd >= len(buckets):
                            buckets.extend(
                                [[] for _ in range(nd - len(buckets) + 1)]
                            )
                        buckets[nd].append(v)
            cur += 1
        return cnt, tot
    heap = hubs[:]
    for h in hubs:
        dist[h] = 0
    heapify(heap)
    push = heappush
    pop = heappop
    while heap:
        code = pop(heap)
        d = code >> 13
        u = code & 8191
        if d != dist[u]:
            continue
        cnt += 1
        tot += d
        if cnt == n:
            break
        for w, v in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd << 13) | v)
    return cnt, tot


def run_packed(adj, n, hubs, small):
    dist = [INF] * n
    cnt = 0
    tot = 0
    if small:
        buckets = [[]]
        for h in hubs:
            dist[h] = 0
            buckets[0].append(h)
        cur = 0
        while cnt < n:
            while cur < len(buckets) and not buckets[cur]:
                cur += 1
            if cur == len(buckets):
                break
            bucket = buckets[cur]
            while bucket:
                u = bucket.pop()
                if dist[u] != cur:
                    continue
                cnt += 1
                tot += cur
                for e in adj[u]:
                    v = e & 8191
                    nd = cur + (e >> 13)
                    if nd < dist[v]:
                        dist[v] = nd
                        if nd >= len(buckets):
                            buckets.extend(
                                [[] for _ in range(nd - len(buckets) + 1)]
                            )
                        buckets[nd].append(v)
            cur += 1
        return cnt, tot
    heap = hubs[:]
    for h in hubs:
        dist[h] = 0
    heapify(heap)
    push = heappush
    pop = heappop
    while heap:
        code = pop(heap)
        d = code >> 13
        u = code & 8191
        if d != dist[u]:
            continue
        cnt += 1
        tot += d
        if cnt == n:
            break
        for e in adj[u]:
            v = e & 8191
            nd = d + (e >> 13)
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd << 13) | v)
    return cnt, tot


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve(data)
        if name.endswith(".in"):
            name = name[:-3] + ".out"
        with open(os.path.join(out_dir, name), "w") as f:
            f.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
