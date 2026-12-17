"""Multi-source Dijkstra over up to 32 weighted directed maps.

For each map we need only two numbers: how many nodes are reachable from
the nearest hub, and the sum of their shortest distances.  One Dijkstra
run seeded with every hub at distance 0 settles nodes in distance order,
so the count and the sum accumulate as nodes settle and no final scan of
the distance array is needed.

Speed choices, all measured against plainer variants on synthetic maps
shaped like the brief's (dense, chains, grids, sparse, zero-weight):

- The brief's input is plain integers separated by one space or LF,
  so turning separators into commas lets the C JSON scanner
  (``_json.make_scanner``, imported directly to skip compiling the
  ``json`` package) read the whole input as one array of ints, about
  twice as fast as ``map(int, data.split())`` on the practice set.
  Anything that does not fit that shape falls back to the split parse.
- Roads live in per-node adjacency lists, each road one packed
  integer ``weight << 13 | target`` (targets are below 5000 < 8192),
  which builds cheaper than a tuple and keeps the lists dense; this
  measured faster than tuple roads at every map size tried.  Heap
  entries are packed the same way, ``distance << 13 | node``, so heap
  comparisons are single-integer compares and stale entries are
  recognised by comparing against the settled distance array.
- When every road in a map is at most 5 long, Dial's bucket algorithm
  replaces the heap: distances are small integers, so buckets indexed
  by distance settle nodes in order with no heap operations at all.
  This is the zero-length-roads shape.  The flag is tracked while the
  roads are built (one compare per road) instead of rescanning every
  adjacency list with ``max`` afterwards, which cost a Python-level
  loop over all nodes plus a second pass over the roads.
- ``gc.disable()``: the run allocates many short-lived lists and tuples
  but creates no reference cycles, so cyclic collection is pure cost.
- ``_heapq`` is imported directly instead of ``heapq``: it is the same
  standard-library C accelerator ``heapq`` itself loads, without paying
  to compile ``heapq.py`` on a read-only filesystem every run.
"""

import gc
import os
import sys

try:
    from _heapq import heapify, heappop, heappush
except ImportError:  # pragma: no cover - _heapq is part of CPython
    from heapq import heapify, heappop, heappush

gc.disable()

INF = 1 << 62


class _ScanCtx:
    object_hook = None
    object_pairs_hook = None
    parse_float = float
    parse_int = int
    parse_constant = float
    strict = True
    memo = {}


def parse_ints(data):
    try:
        from _json import make_scanner
        scan = make_scanner(_ScanCtx())
        text = data.strip().translate(bytes.maketrans(b" \n", b",,"))
        return scan("[" + text.decode("ascii") + "]", 0)[0]
    except Exception:
        return list(map(int, data.split()))


def solve(data):
    """Return one 'reachable sum' line per map in the input bytes."""
    nums = parse_ints(data)
    pos = 1
    out = []
    for _ in range(nums[0]):
        n = nums[pos]
        m = nums[pos + 1]
        s = nums[pos + 2]
        pos += 3
        hubs = nums[pos:pos + s]
        pos += s
        adj = [[] for _ in range(n)]
        end = pos + 3 * m
        small = True
        while pos < end:
            w = nums[pos + 2]
            adj[nums[pos]].append((w << 13) | nums[pos + 1])
            if w > 5:
                small = False
            pos += 3
        cnt, tot = run_packed(adj, n, hubs, small)
        out.append(f"{cnt} {tot}")
    return "\n".join(out) + "\n"


def run_packed(adj, n, hubs, small):
    # A repeated hub would settle (and count) twice; s <= 10, so
    # deduping here is nearly free and keeps the count honest.
    hubs = list(dict.fromkeys(hubs))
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
