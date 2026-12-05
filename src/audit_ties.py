"""Prove and enumerate the Tokyo ordinary-ticket optima for both route shapes."""
from itertools import groupby

from search import build_moves, ranked_routes
from solve import describe
from tokyo import fare_pairs, load_network
from verify import verify


def main():
    graph = load_network()
    pairs = list(fare_pairs(graph))
    moves = build_moves(graph, 'registered')
    for closed in (False, True):
        maximum = None
        next_distance = None
        witnesses = []
        for route, distance, bound in ranked_routes(graph, pairs, moves, terminal_closure=closed):
            if maximum is None:
                maximum = distance
            elif distance < maximum:
                next_distance = distance
                break
            witness = describe(graph, pairs, route, distance, bound, 'registered', closed)
            verify(witness, graph)
            witnesses.append(witness)
        if not witnesses:
            raise RuntimeError('No eligible route for this shape')

        shape = 'circuit at destination' if closed else 'six-shape off'
        print(f'{shape}, {maximum / 10:.1f} km over {len(pairs)} fare pairs')
        witnesses.sort(key=lambda w: (w['operating'], [m['id'] for m in w['movements']]))
        for number, (walk, variants) in enumerate(groupby(witnesses, key=lambda w: w['operating']), 1):
            print(f'  Station sequence {number}: {walk[0]} → {walk[-1]}')
            if closed:
                arrival = walk.index(walk[-1])
                print(f'    Circuit from {walk[-1]} towards {walk[arrival + 1]}')
            for witness in variants:
                print('    ' + ' / '.join(m['instruction'] for m in witness['movements']))
        if next_distance is not None:
            print(f'  Best remaining distance: {next_distance / 10:.1f} km', flush=True)


if __name__ == '__main__':
    main()
