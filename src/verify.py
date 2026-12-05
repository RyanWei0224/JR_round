"""Replay a saved route against the rail data and named permissions, without a solver."""
import argparse
import json
from itertools import pairwise
from pathlib import Path

from search import KANDA_POLICIES, PROFILES, build_moves
from tokyo import fare_pairs, length, load_network


def verify(result, graph):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    profile = result['profile']
    require(profile in PROFILES, 'unknown profile')
    kanda = result.get('kanda_policy', 'regular')
    require(kanda in KANDA_POLICIES or kanda == 'off', 'unknown Kanda policy')
    pairs = list(fare_pairs(graph))
    fares = {frozenset((a, b)): distance for a, b, distance in pairs}
    path = result['canonical']
    require(len(path) >= 2, 'empty route')
    allow_six_shape = result.get('allow_six_shape', profile == 'terminal')
    require(type(allow_six_shape) is bool and (profile != 'terminal' or allow_six_shape),
            'invalid six-shape setting')
    distinct_part = path[:-1] if allow_six_shape else path
    require(len(distinct_part) == len(set(distinct_part)), 'repeated canonical station')
    if profile == 'terminal':
        require(path[-1] in path[1:-1], 'destination was not visited earlier')
    if allow_six_shape:
        sections = [frozenset(pair) for pair in pairwise(path)]
        require(len(sections) == len(set(sections)), 'repeated canonical section')
    endpoints = {path[0], path[-1]}
    require((path[0], path[-1]) == (result['origin'], result['destination']), 'wrong endpoints')
    pair = frozenset(endpoints)
    require(pair in fares and fares[pair] == result['fare_distance'], 'invalid ¥160 pair')
    require(result['ticket_yen'] == 160 and result['units'] == '0.1 operating km', 'wrong fare or units')
    require((len(graph), sum(map(len, graph.values())) // 2, len(pairs)) ==
            (result['graph_stations'], result['graph_sections'], result['permitted_fare_pairs']),
            'graph changed')

    # Old witnesses can request the former, narrower catalog.
    moves = build_moves(graph, profile, 'regular' if kanda == 'off' else kanda)
    catalog = {(m.name, m.logical): m for m in moves
               if kanda != 'off' or m.name not in ('160-4.2-kanda', '160-4.2-yoyogi-chuo-saikyo')}
    entries = {m['offset']: m for m in result['movements']}
    require(len(entries) == len(result['movements']), 'duplicate movement offset')
    occupied = set(path)
    actual = [path[0]]
    i = 0
    while i < len(path) - 1:
        entry = entries.pop(i, None)
        if entry:
            key = entry['id'], tuple(entry['logical'])
        else:
            key = 'rail', tuple(path[i:i+2])
        require(key in catalog, f'missing permitted movement at offset {i}')
        move = catalog[key]
        if len(actual) > 1:
            require(actual[-2] != move.ridden[1],
                    f'unauthorized reversal at {actual[-1]} back toward {move.ridden[1]}')
        next_index = i + len(move.logical) - 1
        require(tuple(path[i:next_index+1]) == move.logical, 'logical legs do not match')
        require(move.endpoint == '-' or set(move.endpoint.split('+')) <= endpoints,
                'named endpoint condition fails')
        if entry:
            require(tuple(entry['operating']) == move.ridden, 'incorrect exception expansion')
            require(entry['instruction'] == move.instruction, 'incorrect transfer instruction')
        if profile == 'exclusive':
            extra = set(move.ridden) - set(move.logical)
            require(not occupied.intersection(extra), 'excursion reuses an unrelated station')
            occupied.update(extra)
        actual.extend(move.ridden[1:])
        i = next_index
    require(not entries and actual == result['operating'], 'unmatched movement or mileage walk')
    require(length(graph, path) == result['canonical_distance'], 'incorrect base distance')
    score = length(graph, actual)
    require(score == result['objective'], 'incorrect operating distance')
    require(result['status'] == 'OPTIMAL' and result['upper_bound'] == score,
            'bound metadata mismatch')
    return score


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    graph = load_network()
    for path in parser.parse_args().files:
        data = json.loads(path.read_text())
        print(f'{path}: {verify(data, graph)/10:.1f} km replayed '
              f'({data["profile"]}, Kanda {data.get("kanda_policy", "regular")})')
