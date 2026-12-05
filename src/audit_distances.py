"""Cross-check Tokyo stations, sections and ¥160 pairs against Farert's fare database."""
import hashlib
import sqlite3
import unicodedata
from collections import defaultdict
from itertools import pairwise

from tokyo import ROOT, fare_pairs, load_network


def normalized(station):
    return unicodedata.normalize('NFKC', station).removeprefix('(臨)').removesuffix('(臨)')


def reference_network(connection):
    rows = connection.execute("""
        SELECT rowid, samename || name FROM t_station
        WHERE urbanid = (SELECT urbanid FROM t_station WHERE name = '東京')
    """)
    stations = {key: normalized(name) for key, name in rows}
    # These three legal-area stations are beyond Kururi on its suspended branch.
    suspended = {'平山', '上総松丘', '上総亀山'}
    names = set(stations.values())
    if len(stations) != len(names) or not suspended <= names:
        raise ValueError('Unexpected station identities in reference database')
    graph = {s: {} for s in names - suspended}
    # In this edition IDs below 0x1000 are conventional JR lines. Shinkansen,
    # connecting companies and BRT have separate ID ranges. Sales-km sentinels
    # stand for linked through-service stations on other lines.
    sections = connection.execute("""
        SELECT line_id, station_id, sales_km FROM t_lines
        WHERE line_id < 4096 AND sales_km NOT IN (-32768, 32767)
        ORDER BY line_id, sales_km
    """)
    lines = defaultdict(list)
    for line, station, distance in sections:
        lines[line].append((stations.get(station), distance))
    for stops in lines.values():
        for (u, a), (v, b) in pairwise(stops):
            if u in graph and v in graph:
                if b <= a or graph[u].get(v, b - a) != b - a:
                    raise ValueError(f'Inconsistent reference distance for {u} to {v}')
                graph[u][v] = graph[v][u] = b - a
    return graph, names


def short_pairs(graph):
    # Enumerate every simple walk whose accumulated distance is at most 3 km.
    # All sections have positive length, so this also finds every shortest path
    # within the fare band. This uses no project Dijkstra or line inventory.
    pairs = set()
    for start in graph:
        stack = [(start, {start}, 0)]
        while stack:
            station, visited, distance = stack.pop()
            for next_station, step in graph[station].items():
                if next_station not in visited and distance + step <= 30:
                    pairs.add(tuple(sorted((start, next_station))))
                    stack.append((next_station, visited | {next_station}, distance + step))
    pairs.discard(tuple(sorted(('北千住', '綾瀬'))))
    return pairs


def edge_weights(graph):
    return {(u, v): weight for u, neighbors in graph.items() for v, weight in neighbors.items() if u < v}


if __name__ == '__main__':
    database = ROOT / 'sources/farert/jrdbNewest.db'
    if not database.is_file():
        raise SystemExit('See sources/farert/SOURCE.md to obtain the comparison database.')
    digest = hashlib.sha256(database.read_bytes()).hexdigest()
    print('Farert database SHA-256:', digest)
    if digest != 'a4aaaa264ddc3192efe35c1352eea91dea03490035e8e8870519f025684474cd':
        raise SystemExit('This schema and its encodings were checked for the pinned edition only.')
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as connection:
        print('Edition:', connection.execute('SELECT * FROM t_dbsystem').fetchone())
        reference, legal_stations = reference_network(connection)
    raw = load_network()
    model = {normalized(u): {normalized(v): w for v, w in stops.items()} for u, stops in raw.items()}
    if len(model) != len(raw) or model.keys() != reference.keys():
        raise ValueError(f'Different station sets: {model.keys() ^ reference.keys()}')
    print(f'{len(legal_stations)} Tokyo-area stations in Farert. Both active sets contain the same {len(model)}.')
    current, independent = edge_weights(model), edge_weights(reference)
    if current.keys() != independent.keys():
        raise ValueError(f'Different section sets: {current.keys() ^ independent.keys()}')
    discrepancies = [edge for edge in current if current[edge] != independent[edge]]
    for edge in discrepancies:
        print(*edge, 'project', current[edge], 'Farert', independent[edge], '(tenths of km)')
    print(f'Identical set of {len(current)} sections. {len(current) - len(discrepancies)} weights match directly.')
    pairs = {tuple(sorted((normalized(u), normalized(v)))) for u, v, _ in fare_pairs(raw)}
    other_pairs = short_pairs(reference)
    if pairs != other_pairs:
        raise ValueError(f'Different ¥160 pairs: {pairs ^ other_pairs}')
    print(f'Identical set of {len(pairs)} unordered ¥160 pairs.')
