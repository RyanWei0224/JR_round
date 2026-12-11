"""Count station-simple paths on the published graph. Optional dependency: Graphillion 2.1."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import heappop, heappush
from itertools import accumulate, pairwise

from graphillion import GraphSet

from audit_vlpi import read


def ordered_edges(chains):
    # Process each degree-two chain consecutively to keep the decision diagram small.
    incident = defaultdict(list)
    for i, chain in enumerate(chains):
        incident[chain[0]].append((chain[-1], i))
        incident[chain[-1]].append((chain[0], i))

    def ordering(start):
        queue, visited, used, edges = [start], {start}, set(), []
        for at in queue:
            for to, i in sorted(incident[at], key=lambda e: len(incident[e[0]])):
                if to not in visited:
                    visited.add(to)
                    queue.append(to)
                if i not in used:
                    used.add(i)
                    chain = chains[i]
                    edges.extend(pairwise(chain if chain[0] == at else chain[::-1]))
        return edges

    def width(edges):
        remaining = Counter(v for edge in edges for v in edge)
        active = set()
        widths = []
        for edge in edges:
            for v in edge:
                active.add(v)
                remaining[v] -= 1
                if not remaining[v]:
                    active.remove(v)
            widths.append(len(active))
        return max(widths), sum(2**w for w in widths)

    return min((ordering(start) for start in incident), key=width)


def eligible_pairs(graph, names, limit):
    for a in graph:
        queue, distances = [(0, a)], {a: 0}
        while queue:
            d, b = heappop(queue)
            if distances[b] != d:
                continue
            if a < b and {names[a], names[b]} != {'北千住', '綾瀬'}:
                yield a, b, d
            for v, w in graph[b].items():
                if d + w <= limit and d + w < distances.get(v, limit + 1):
                    distances[v] = d + w
                    heappush(queue, (d + w, v))


def count_bands(graph, names, chains, limits):
    # An endpoint inside a chain can reach either junction. The middle path
    # cannot re-enter that chain. If both endpoints lie on one chain, also
    # count the direct subpath and require the two approach pieces to be disjoint.
    choices = {}
    lengths = {}
    split_chains = []
    weight = {}
    for k, chain in enumerate(chains):
        left, right = chain[0], chain[-1]
        assert left != right
        km = list(accumulate((graph[u][v] for u, v in pairwise(chain)), initial=0))
        lengths[k] = km[-1]
        for i, station in enumerate(chain[1:-1], 1):
            assert len(graph[station]) == 2 and station not in choices
            choices[station] = [(left, k, km[i]), (right, k, km[-1] - km[i])]
        for station in (left, right):
            choices[station] = [(station, -1, 0)]
        # Keep parallel junction-to-junction chains distinct with a private vertex.
        mid = len(names) + k
        split_chains.append((left, mid, right))
        weight[frozenset((left, mid))] = km[-1]
        weight[frozenset((right, mid))] = 0
    assert choices.keys() == graph.keys()
    GraphSet.set_universe([(u, v, weight[frozenset((u, v))]) for u, v in ordered_edges(split_chains)],
                          traversal='as-is')

    counts, maxima, pairs = Counter(), Counter(), Counter()
    requests = defaultdict(list)
    for a, b, shortest in eligible_pairs(graph, names, max(limits)):
        band = next(n for n in limits if shortest <= n)
        pairs[band] += 1
        shared = choices[a][0][1] == choices[b][0][1] != -1
        if shared:
            counts[band] += 1
            maxima[band] = max(maxima[band], abs(choices[a][0][2] - choices[b][0][2]))
        for u, i, first in choices[a]:
            for v, j, last in choices[b]:
                approach = first + last
                if shared and (u == v or approach > lengths[i]):
                    continue
                key = (u, v, i, j) if u <= v else (v, u, j, i)
                requests[key].append((band, approach))

    @lru_cache(maxsize=1)
    def between(u, v):
        return GraphSet.paths(u, v)

    for (u, v, i, j), uses in sorted(requests.items()):
        count, km = 1, 0  # Two approach segments can meet at the same junction.
        if u != v:
            paths = between(u, v)
            for station, k in ((u, i), (v, j)):
                if k != -1:
                    paths = paths.excluding((station, len(names) + k))
            count = paths.len()
            if count == 0:
                continue
            km = sum(weight[frozenset(edge)] for edge in next(paths.max_iter()))
        for band, approach in uses:
            counts[band] += count
            maxima[band] = max(maxima[band], km + approach)
    return counts, maxima, pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--distance-bands', action='store_true',
                        help='also solve every pair at most 6, 10 and 15 km apart (longer run)')
    args = parser.parse_args()
    core = read('core')
    names = core['st']['name']
    graph = defaultdict(dict)
    for a, b, w, *_ in core['seg']:
        graph[a][b] = graph[b][a] = w
    chains = [row['st'] for row in core['jgraph']['chains']]
    edges = ordered_edges(chains)
    assert len(edges) == len({frozenset(e) for e in edges}) == len(core['seg'])
    GraphSet.set_universe([(a, b, graph[a][b]) for a, b in edges], traversal='as-is')

    def longest(paths):
        return sum(graph[a][b] for a, b in next(paths.max_iter()))

    a, b = (names.index(s) for s in ('北小金', '馬橋'))
    champion_count = GraphSet.paths(a, b).len()
    cycle, unrestricted = longest(GraphSet.cycles()), longest(GraphSet.paths())
    print(f'北小金–馬橋: {champion_count:,} paths; longest cycle {cycle / 10} km; '
          f'unrestricted path {unrestricted / 10} km.', flush=True)
    assert (champion_count, cycle, unrestricted) == (8231115, 10184, 14276)
    limits = (30, 60, 100, 150) if args.distance_bands else (30,)
    counts, maxima, pairs = count_bands(graph, names, chains, limits)
    for limit in limits:
        included = [n for n in limits if n <= limit]
        count = sum(counts[n] for n in included)
        number = sum(pairs[n] for n in included)
        maximum = max(maxima[n] for n in included)
        print(f'≤{limit / 10:g} km: {number} pairs, {count:,} simple paths, longest {maximum / 10} km.')
        assert maximum == {30: 10354, 60: 10490, 100: 10757, 150: 10787}[limit]
        if limit == 30:
            assert (number, count) == (606, 2318101324)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable the audit checks.')
    main()
