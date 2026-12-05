"""Tokyo suburban-area operating distances, in tenths of a kilometre."""
import heapq
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_network():
    catalog = {line['name']: line['rows'] for line in
               json.loads((ROOT / 'sources/catalog/lines.json').read_text())}
    network = defaultdict(dict)
    for row in (ROOT / 'data/tokyo-lines.tsv').read_text().splitlines():
        if not row or row.startswith('#'):
            continue
        line, start, finish = row.split('\t')
        rows = catalog[line]
        names = [s['station'] for s in rows]
        first, last = names.index(start), names.index(finish)
        if first >= last:
            raise ValueError(f'Invalid line interval: {line}, {start}, {finish}')
        for a, b in zip(rows[first:last], rows[first + 1:last + 1]):
            u, v = a['station'], b['station']
            d = b['eigyoDeciKm'] - a['eigyoDeciKm']
            if d <= 0 or network[u].get(v, d) != d:
                raise ValueError(f'Conflicting operating distance: {line}, {u}, {v}, {d}')
            network[u][v] = network[v][u] = d
    return dict(network)


def fare_pairs(network):
    """Distinct endpoints with a <=3.0 km pricing path, including non-neighbours."""
    for source in sorted(network):
        distances = {source: 0}
        queue = [(0, source)]
        while queue:
            cost, u = heapq.heappop(queue)
            if cost != distances[u]:
                continue
            if source < u and {u, source} != {'北千住', '綾瀬'}:
                yield source, u, cost
            for v, length in network[u].items():
                candidate = cost + length
                if candidate <= 30 and candidate < distances.get(v, 31):
                    distances[v] = candidate
                    heapq.heappush(queue, (candidate, v))


def length(network, stations):
    return sum(network[u][v] for u, v in zip(stations, stations[1:]))
