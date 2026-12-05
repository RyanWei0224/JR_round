"""Check the published two-turnback routes with the documented paid Kaiji connection."""
import argparse
import json

from search import Move, build_moves, optimize
from tokyo import ROOT, fare_pairs, length, load_network
from verify import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solve', action='store_true', help='also compute both model upper bounds')
    args = parser.parse_args()
    graph = load_network()
    catalog = build_moves(graph, 'registered')
    # The rider boarded at Shinjuku and changed at Tokyo to reach Akihabara.
    # Intermediate names describe operating distance, including stations passed.
    inbound = tuple('新宿 代々木 千駄ケ谷 信濃町 四ツ谷 市ケ谷 飯田橋 水道橋 御茶ノ水 神田'.split())
    kaiji = Move('kaiji-kanda', inbound + ('秋葉原',), inbound + ('東京', '神田', '秋葉原'))
    nippori = next(move for move in catalog if move.name == '160-2.1' and move.logical[0] == '三河島')
    pairs = list(fare_pairs(graph))
    additions = [length(graph, m.ridden) - length(graph, m.logical) for m in (nippori, kaiji)]

    for profile in ('exclusive', 'terminal'):
        reference = json.loads((ROOT / f'results/tokyo-{profile}.json').read_text())
        verify(reference, graph)
        logical = reference['canonical']
        ridden = []
        index = 0
        used = []
        while index < len(logical) - 1:
            for move in (nippori, kaiji):
                if tuple(logical[index:index + len(move.logical)]) == move.logical:
                    ridden.extend(move.ridden[:-1])
                    index += len(move.logical) - 1
                    used.append(move.name)
                    break
            else:
                ridden.append(logical[index])
                index += 1
        ridden.append(logical[-1])
        if used != [nippori.name, kaiji.name]:
            raise ValueError('Reference route does not contain the two published junction movements')
        distance = length(graph, ridden)
        print(f'{logical[0]} → {logical[-1]}: {length(graph, logical)/10:.1f} + '
              f'{additions[0]/10:.1f} + {additions[1]/10:.1f} = {distance/10:.1f} km, '
              f'{ridden.count("東京")} visits to Tokyo')
        if args.solve:
            _, score, bound = optimize(graph, pairs, catalog + [kaiji],
                                       terminal_closure=profile == 'terminal')
            print(f'  Registered movements plus this inbound Kaiji: '
                  f'optimum {score/10:.1f} km, bound {bound/10:.1f} km')


if __name__ == '__main__':
    main()
