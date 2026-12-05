"""Measure the effects of endpoint, reversal and skipped-junction assumptions."""
import argparse

from search import Move, build_moves, optimize
from tokyo import fare_pairs, load_network


def hypothetical_skip(graph, junction, turn):
    # Let the passenger join/leave at the nearest tariff station on either
    # branch. This includes every longer stop spacing on those same branches.
    branch_a, branch_b = sorted(graph[junction].keys() - {turn})
    path = (branch_a, junction, branch_b)
    move = Move('hypothetical-skip', path, (branch_a, junction, turn, junction, branch_b))
    return [move, move.reverse()]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    graph = load_network()
    pairs = list(fare_pairs(graph))
    registered = build_moves(graph, 'registered')
    relaxed = build_moves(graph, 'relaxed')
    hypotheses = [m for m in relaxed if m.name.startswith('potential-')]
    shorter_stops = (hypothetical_skip(graph, '代々木', '新宿') +
                     hypothetical_skip(graph, '東神奈川', '横浜'))
    kanda = hypothetical_skip(graph, '神田', '東京')
    cases = [
        ('All seven hypothetical movements, registered endpoint conditions', registered + hypotheses, False),
        ('All relaxed movements, separate permission for each reversal', relaxed, True),
        ('Also allow nearest-branch boarding at Yoyogi and Higashi-Kanagawa', relaxed + shorter_stops, True),
        ('Also grant an unrestricted Kanda skip', relaxed + shorter_stops + kanda, True),
    ]
    for label, moves, protect in cases:
        for closed in (False, True):
            route, score, bound = optimize(graph, pairs, moves, workers=args.workers,
                                           terminal_closure=closed, require_turnback_permission=protect)
            print(f'{label} | circuit closure {closed} | {route[0].logical[0]} → '
                  f'{route[-1].logical[-1]} | {score/10:.1f} km | upper bound {bound/10:.1f}', flush=True)
