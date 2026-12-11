"""Replay the archived VLPI graph and its two interactive timetable sections."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import accumulate, pairwise

from audit_distances import edge_weights, short_pairs
from tokyo import ROOT, length, load_network

CACHE = ROOT / 'sources/route-reports/vlpi-jr'


def station(name):
    # Our source uses prefixed disambiguators, VLPI uses suffixed ones.
    return re.sub(r'^\([^()]+\)|\([^()]+\)$', '', unicodedata.normalize('NFKC', name))


def read(name):
    return json.loads((CACHE / 'data' / f'{name}.json').read_text())


def graph_check(core):
    names = list(map(station, core['st']['name']))
    graph = {name: {} for name in names}
    assert len(graph) == len(names)
    for a, b, weight, *_ in core['seg']:
        u, v = names[a], names[b]
        assert v not in graph[u]
        graph[u][v] = graph[v][u] = weight
    project = load_network()
    active = {station(s): {station(t): w for t, w in adj.items()} for s, adj in project.items()}
    assert len(active) == len(project) == 748
    assert graph.keys() - active.keys() == {'平山', '上総松丘', '上総亀山'}
    sections = edge_weights(graph)
    assert {e: w for e, w in sections.items() if set(e) <= active.keys()} == edge_weights(active)
    assert len(edge_weights(active)) == 779 and len(sections) == 782
    pairs = short_pairs(graph)
    assert short_pairs(active) < pairs and len(pairs) == 606
    assert pairs - short_pairs(active) == {tuple(sorted(('平山', '上総松丘')))}
    print('All 779 active section weights agree. Only extra ¥160 pair is 平山–上総松丘.')
    saved = {}
    for path in sorted((ROOT / 'results').glob('tokyo-*.json')):
        witness = json.loads(path.read_text())
        for field, km in [('canonical', 'canonical_distance'), ('operating', 'objective')]:
            walk = list(map(station, witness[field]))
            assert length(graph, walk) == witness[km], path.name
        saved[path.stem] = list(map(station, witness['operating']))
    rows = core['top'] + core['pairRoutes'] + [r['route'] for r in core['ladder'] if r.get('route')]
    for row in rows:
        path = row['st']
        assert len(set(path)) == len(path) and (path[0], path[-1]) == (row['a'], row['b'])
        assert length(graph, [names[i] for i in path]) == row['t'], row['id']
    champion = [names[i] for i in core['champion']['st']]
    assert champion in (saved['tokyo-simple'], saved['tokyo-simple'][::-1])
    print(f'{len(saved)} project witnesses and {len(rows)} VLPI route records agree with the section table.')
    return names, graph, saved


def detour_walk(tab):
    detours = {detour['st'][0]: detour['st'] for detour in tab['tbs']}
    walk = []
    for station_id in tab['route']:
        walk.append(station_id)
        if station_id in detours:
            excursion = detours[station_id]
            walk.extend(excursion[1:])
            walk.extend(excursion[-2::-1])
    return walk


def check_plans(block, walk, cumulative, night, window, leg_table=None, transfer_table=None):
    for dep, plan in zip(block['deps'], block['plans'], strict=True):
        legs, transfers = plan['L'], plan['T']
        if leg_table is not None:
            legs = [leg_table[i] for i in legs]
            transfers = [transfer_table[i] for i in transfers]
        assert len(transfers) + 1 == len(legs)
        assert dep[:4] == [legs[0][0], legs[-1][1], legs[-1][1] - legs[0][0], len(transfers)]
        pos = 0
        for i, leg in enumerate(legs):
            board, arrive, start, end = leg[:4]
            distance = leg[7]
            if leg_table is None:
                assert start == pos
                pos = end
                assert cumulative[end] - cumulative[start] == distance
            else:
                assert walk[pos] == start
                pos = cumulative.index(cumulative[pos] + distance, pos + 1)
                assert walk[pos] == end
            assert board <= arrive
            if i < len(transfers):
                following = legs[i + 1][0]
                assert following - arrive >= transfers[i][0]
                if max(window[0], arrive) < min(window[1], following):
                    assert walk[pos] in night
        assert pos == len(walk) - 1
    return len(block['plans'])


def timetable_check(core, names, graph, saved):
    from new_year_trains import overnight_stations
    approved = {i for i, name in enumerate(names) if name in overnight_stations()}
    assert len(approved) == 113 and set(core['night']['st']) - approved == {names.index('東千葉')}
    for suffix in ('', '_strict'):
        plain, tb = read('plans' + suffix), read('turnback' + suffix)['tt']
        night = approved | set(plain['meta']['night']['extra'])
        window = plain['meta']['W']
        n_plain = n_tb = 0
        for direction in ('fwd', 'rev'):
            champ = plain['champion']
            walk = champ[direction]['route']
            sums = list(accumulate((graph[names[u]][names[v]] for u, v in pairwise(walk)), initial=0))
            for by_dir in [champ, *champ['prof'].values()]:
                n_plain += check_plans(by_dir[direction], walk, sums, night, window)
        for tab_name, tab in tb['tabs'].items():
            expanded = detour_walk(tab)
            if tab_name == 'ends':
                sequence = [names[i] for i in expanded]
                assert sequence in (saved['tokyo-registered'], saved['tokyo-registered'][::-1])
            for direction in ('fwd', 'rev'):
                walk = expanded if direction == 'fwd' else expanded[::-1]
                sums = list(accumulate((graph[names[u]][names[v]] for u, v in pairwise(walk)), initial=0))
                assert sums[-1] == tab['ridden10']
                for by_dir in tab['prof'].values():
                    n_tb += check_plans(by_dir[direction], walk, sums, night, window, tb['legs'], tb['tr'])
        print(f'{suffix.lstrip("_") or "default"}: {n_plain} §8 and {n_tb} §9 itineraries pass route, '
              'distance, endpoint clock, transfer and overnight checks.')


def clock_check(names, details=False):
    """Compare distinct published endpoint clocks with organized calls for the same train and station."""
    epoch = datetime(2026, 12, 31)
    def minute(clock):
        return int((datetime.fromisoformat(clock) - epoch).total_seconds() // 60)

    calls = defaultdict(set)
    files = (ROOT / 'sources/timetables/new-year-2026/organized').glob('*.tsv.gz')
    for file in files:
        with gzip.open(file, 'rt') as source:
            for row in csv.DictReader(source, delimiter='\t'):
                arr, dep = row['arrival_jst'], row['departure_jst']
                key = row['train'], station(row['station'])
                calls[key].add((minute(arr) if arr else None, minute(dep) if dep else None))

    tt = read('turnback')['tt']
    events = set()
    for dirs in tt['tabs']['ends']['prof'].values():
        for block in dirs.values():
            for plan in block['plans']:
                for i in plan['L']:
                    dep, arr, start, end, train, *_ = tt['legs'][i]
                    numbers = tt['strings'][train].split()[0].split('→')
                    events.add((numbers[0], names[start], 1, dep))
                    events.add((numbers[-1], names[end], 0, arr))
    offsets = Counter()
    other = 0
    for number, name, column, clock in sorted(events):
        candidates = calls[number, name]
        if any(call[column] == clock for call in candidates):
            continue
        arrivals = {a for a, d in candidates if a is not None and d == clock}
        if column == 0 and len(arrivals) == 1:
            actual = arrivals.pop()
            offsets[clock - actual] += 1
            if details:
                print(f'{number} {name}  {(epoch + timedelta(minutes=actual)):%m-%d %H:%M} 着  '
                      f'{(epoch + timedelta(minutes=clock)):%H:%M} 発 (VLPI arrival)')
        else:
            other += 1
            if details:
                print('Unresolved', number, name, 'departure' if column else 'arrival', clock, sorted(map(str, candidates)))
    assert (395, 397) in calls['519S', '柏'] and ('519S', '柏', 0, 397) in events
    print(f'{len(events)} distinct §9 ordinary-train endpoint clocks: '
          f'{len(events) - sum(offsets.values()) - other} exact, {sum(offsets.values())} arrivals '
          f'match departures instead (minutes late: {dict(sorted(offsets.items()))}), {other} unresolved.')
    assert len(events) == 2653 and offsets == {1: 36, 2: 1} and other == 0


def mini_check(mini):
    graph = [dict() for _ in mini['nodes']]
    for a, b, w in mini['edges']:
        graph[a][b] = graph[b][a] = w
    scores = []
    def visit(at, used, km):
        if at == mini['t']:
            scores.append(km)
            return
        for to, w in graph[at].items():
            if to not in used:
                visit(to, used | {to}, km + w)
    visit(mini['s'], {mini['s']}, 0)
    assert (len(scores), max(scores)) == (17, 471)
    print('Teaching example: 17 simple paths, longest 47.1 km.')


def night_comparison():
    from audit_new_year import efficient, forward_arrivals
    from new_year_trains import WALK, load_runs
    from time_1048 import display
    runs = load_runs()
    for profile in ('tight', 'relaxed'):
        for reverse in (False, True):
            end = 0 if reverse else len(WALK) - 1
            for window in (None, (1515, 1695)):
                starts = forward_arrivals(runs, reverse, [end], profile=profile, closed_wait_window=window)[end]
                print(profile, WALK[-1 if reverse else 0], '01:15–04:15' if window else '03:00',
                      ' '.join(f'{display(d)}/{display(a)}' for d, a in efficient(starts)))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable the audit checks.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--night', action='store_true', help='also compare the two night rules on our dated trains')
    parser.add_argument('--clock-differences', action='store_true', help='list each discrepant default §9 ordinary-train event')
    args = parser.parse_args()
    with (CACHE / 'manifest.tsv').open() as source:
        for row in csv.DictReader(source, delimiter='\t'):
            data = (CACHE / row['file']).read_bytes()
            assert len(data) == int(row['bytes']) and hashlib.sha256(data).hexdigest() == row['sha256']
    core = read('core')
    names, graph, saved = graph_check(core)
    mini_check(core['mini'])
    timetable_check(core, names, graph, saved)
    clock_check(names, args.clock_differences)
    if args.night:
        night_comparison()
