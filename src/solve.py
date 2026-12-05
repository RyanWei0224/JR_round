"""Compute a maximum and save its station-level witness for a Tokyo model."""
import argparse
import json
from pathlib import Path

from search import KANDA_POLICIES, PROFILES, build_moves, optimize
from tokyo import fare_pairs, length, load_network
from verify import verify


def describe(graph, pairs, moves, objective, bound, profile, allow_six_shape=False, kanda='regular'):
    canonical = [moves[0].logical[0]]
    operating = [canonical[0]]
    permissions = []
    for move in moves:
        if canonical[-1] != move.logical[0] or operating[-1] != move.ridden[0]:
            raise RuntimeError('Non-contiguous solution')
        if move.name != 'rail':
            permissions.append({
                'id': move.name, 'offset': len(canonical) - 1,
                'logical': move.logical, 'operating': move.ridden,
                'instruction': move.instruction,
            })
        canonical.extend(move.logical[1:])
        operating.extend(move.ridden[1:])
    origin, destination = canonical[0], canonical[-1]
    fare_distance = next(d for a, b, d in pairs if {a, b} == {origin, destination})
    allow_six_shape = allow_six_shape or profile == 'terminal'
    distinct_part = canonical[:-1] if allow_six_shape else canonical
    if len(distinct_part) != len(set(distinct_part)) or objective != length(graph, operating):
        raise RuntimeError('Route reconstruction disagrees with the model')
    if profile == 'terminal' and destination not in distinct_part:
        raise RuntimeError('Route does not close a circuit at its destination')
    return {
        'profile': profile, 'allow_six_shape': allow_six_shape, 'kanda_policy': kanda,
        'units': '0.1 operating km', 'status': 'OPTIMAL',
        'objective': objective, 'upper_bound': bound, 'ticket_yen': 160,
        'origin': origin, 'destination': destination, 'fare_distance': fare_distance,
        'graph_stations': len(graph), 'graph_sections': sum(map(len, graph.values())) // 2,
        'permitted_fare_pairs': len(pairs), 'canonical_distance': length(graph, canonical),
        'canonical': canonical, 'operating': operating, 'movements': permissions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=PROFILES, default='registered')
    parser.add_argument('--kanda', choices=KANDA_POLICIES, default='regular',
                        help='神田–東京 turnback: regular no-supplement trains (default), '
                             'off, or hypothetical nearest-station transfers')
    shape = parser.add_mutually_exclusive_group()
    shape.add_argument('--allow-six-shape', dest='allow_six_shape', action='store_true',
                       help='also allow one circuit to close on the final arrival at the destination')
    shape.add_argument('--no-six-shape', dest='allow_six_shape', action='store_false',
                       help='require distinct logical stations (default)')
    parser.set_defaults(allow_six_shape=None)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.profile == 'terminal' and args.allow_six_shape is False:
        parser.error('the terminal-only profile requires a six-shaped route')
    allow_six_shape = bool(args.allow_six_shape)
    graph = load_network()
    pairs = list(fare_pairs(graph))
    moves, score, bound = optimize(graph, pairs, build_moves(graph, args.profile, args.kanda),
                                   args.workers, exclusive=args.profile == 'exclusive',
                                   terminal_closure=args.profile == 'terminal',
                                   allow_six_shape=allow_six_shape)
    result = describe(graph, pairs, moves, score, bound, args.profile, allow_six_shape, args.kanda)
    verify(result, graph)
    if args.output:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    shape_label = 'allowed' if allow_six_shape else 'off'
    if args.profile == 'terminal':
        shape_label = 'required'
    fare_label = '¥160 base fare' if args.kanda == 'hypothetical' else '¥160'
    print(f"{result['origin']} → {result['destination']}, {fare_label}, "
          f"{score / 10:.1f} km, OPTIMAL ({args.profile}, six-shape {shape_label}, Kanda {args.kanda})")


if __name__ == '__main__':
    main()
