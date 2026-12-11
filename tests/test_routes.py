"""Independent exhaustive oracle on small instances and regression checks on Tokyo."""
import json
import sys
import unittest
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from compare_kaiji import kaiji_connections
from search import PROFILES, Move, build_moves, optimize, ranked_routes
from tokyo import ROOT, fare_pairs, length, load_network
from verify import verify


def brute(graph, pairs, moves, exclusive):
    best = -1
    for a,b,_ in pairs:
        for start,end in ((a,b),(b,a)):
            def search(u, seen, score, previous_station):
                nonlocal best
                if u == end:
                    best = max(best, score)
                    return
                for m in moves:
                    footprint = set(m.logical[1:])
                    if exclusive:
                        footprint |= set(m.ridden) - set(m.logical)
                    guards = set() if m.endpoint == '-' else set(m.endpoint.split('+'))
                    if (m.logical[0] == u and m.ridden[1] != previous_station
                            and not footprint & seen and guards <= {start,end}):
                        search(m.logical[-1], seen | footprint, score + length(graph, m.ridden),
                               m.ridden[-2])
            search(start, {start}, 0, None)
    return best


class Routes(unittest.TestCase):
    def test_free_junction_detours(self):
        graph = load_network()
        detours = {
            '160-4.2-kanda': ('御茶ノ水 神田 東京 神田 秋葉原 御徒町 上野', 26),
            '160-4.2-yoyogi-chuo': ('原宿 代々木 新宿 代々木 千駄ケ谷 信濃町 四ツ谷', 14),
            '160-4.2-yoyogi-yamanote': ('渋谷 原宿 代々木 新宿 代々木 千駄ケ谷', 14),
            '160-4.2-yoyogi-chuo-saikyo': ('渋谷 原宿 代々木 新宿 代々木 千駄ケ谷 信濃町 四ツ谷', 14),
        }
        for profile in PROFILES:
            if profile == 'simple':  # Station-graph baseline without train services.
                continue
            regular = set(build_moves(graph, profile))
            for name, (stations, extra) in detours.items():
                with self.subTest(profile=profile, detour=name):
                    moves = [m for m in regular if m.name == name]
                    walk = tuple(stations.split())
                    self.assertEqual({m.ridden for m in moves}, {walk, walk[::-1]})
                    for m in moves:
                        self.assertEqual(length(graph, m.ridden) - length(graph, m.logical), extra)
            hypothetical = set(build_moves(graph, profile, 'hypothetical'))
            self.assertTrue(regular < hypothetical)
            self.assertEqual({(m.name, m.logical) for m in hypothetical - regular}, {
                ('hypothetical-kanda', ('御茶ノ水', '神田', '秋葉原')),
                ('hypothetical-kanda', ('秋葉原', '神田', '御茶ノ水')),
            })
        with self.assertRaisesRegex(ValueError, 'Unknown Kanda policy'):
            build_moves(graph, 'registered', 'off')

    def test_shorter_nippori_turn_and_combined_kaiji(self):
        graph = load_network()
        witness = json.loads((ROOT / 'results/tokyo-exclusive.json').read_text())
        self.assertEqual((witness['canonical_distance'], witness['objective'], witness['upper_bound']),
                         (10354, 10410, 10410))
        self.assertEqual(witness['operating'].count('御徒町'), 1)
        self.assertNotIn('御徒町', witness['canonical'])
        self.assertEqual(verify(witness, graph), 10410)
        free = set(build_moves(graph, 'registered'))
        for move, extra in zip(kaiji_connections(), (26, 40), strict=True):
            for direction in (move, move.reverse()):
                self.assertNotIn(direction, free)
                self.assertEqual(length(graph, direction.ridden) - length(graph, direction.logical), extra)
                self.assertEqual(direction.ridden.count('神田'), 2)
                self.assertEqual(direction.ridden.count('代々木'), 2 if extra == 40 else 1)

    def test_replay_kanda_settings(self):
        graph = load_network()
        old = json.loads((ROOT / 'results/tokyo-registered.json').read_text())
        self.assertEqual(verify(dict(old, kanda_policy='off'), graph), old['objective'])
        route = json.loads((ROOT / 'results/tokyo-kanda-hypothetical.json').read_text())
        for policy in ('regular', 'off'):
            with self.assertRaisesRegex(ValueError, 'missing permitted movement'):
                verify(dict(route, kanda_policy=policy), graph)
        with self.assertRaisesRegex(ValueError, 'unknown Kanda policy'):
            verify(dict(route, kanda_policy='unknown'), graph)

    def test_connecting_service_tariff_paths(self):
        graph = load_network()
        rail = {m.logical for m in build_moves(graph, 'registered') if m.name == 'rail'}
        via_urawa = '大宮 さいたま新都心 与野 北浦和 浦和 南浦和'
        paths = [(via_urawa, 78), (via_urawa + ' 武蔵浦和', 97),
                 (via_urawa + ' 武蔵浦和 西浦和 北朝霞', 167),
                 ('新小平 西国分寺 国立', 52), ('大宮 北与野 与野本町 南与野 中浦和 武蔵浦和', 74)]
        for sequence, distance in paths:
            stations = sequence.split()
            for path in (stations, stations[::-1]):
                self.assertTrue(set(pairwise(path)) <= rail, path)
                self.assertEqual(length(graph, path), distance)

    def test_exact_integer_model(self):
        # X-Y-Z is a lucrative disconnected cycle. B-D-B is a conditional
        # excursion inside a move. One variant is directional and one is guarded.
        graph = {}
        for a,b,d in [('A','B',1),('B','C',1),('B','D',4),('D','E',3),('E','C',1),
                      ('C','F',1),('B','F',1),('X','Y',90),('Y','Z',90),('X','Z',90)]:
            graph.setdefault(a, {})[b] = d
            graph.setdefault(b, {})[a] = d
        base = [Move('rail',(u,v),(u,v)) for u in graph for v in graph[u]]
        special = Move('transfer',('A','B','C'),('A','B','D','B','C'))
        pairs = [('A','F',2), ('E','F',2)]
        for extras in ([special], [special,special.reverse()],
                       [Move(special.name,special.logical,special.ridden,endpoint='X')]):
            for exclusive in (False, True):
                moves = base + extras
                result, score, bound = optimize(graph, pairs, moves, 1, exclusive)
                self.assertEqual(score, bound)
                self.assertEqual(score, brute(graph, pairs, moves, exclusive))
                self.assertTrue(result)

    def test_pricing_and_shared_track(self):
        graph = load_network()
        pairs = {frozenset((a,b)):d for a,b,d in fare_pairs(graph)}
        self.assertEqual(pairs[frozenset(('馬橋','北小金'))],29)
        self.assertEqual(graph['馬橋']['新松戸']+graph['新松戸']['北小金'],29)
        self.assertNotIn(frozenset(('綾瀬','北千住')),pairs)
        self.assertEqual(graph['東京']['神田'],13)
        self.assertNotIn('上総亀山',graph)
        self.assertIn('白馬',graph)
        self.assertNotIn('南小谷',graph)

    def test_terminal_closure(self):
        # A-B-C-D-B is the only circuit that can close at a ticket endpoint.
        # The lucrative B-X spur cannot be ridden twice. A through move can
        # account for the earlier visit to B without a transfer there.
        graph = {}
        for a, b, km in [('A', 'B', 1), ('B', 'C', 2), ('C', 'D', 3),
                         ('D', 'B', 4), ('B', 'X', 99)]:
            graph.setdefault(a, {})[b] = km
            graph.setdefault(b, {})[a] = km
        moves = [Move('rail', (u, v), (u, v))
                 for u in graph for v in graph[u] if u != 'A']
        through = ('A', 'B', 'C')
        moves.append(Move('through', through, through))
        route, score, upper = optimize(graph, [('A', 'B', 1)], moves,
                                       workers=1, terminal_closure=True)
        self.assertEqual([move.logical for move in route], [through, ('C', 'D'), ('D', 'B')])
        self.assertEqual((score, upper), (10, 10))
        self.assertEqual(optimize(graph, [('A', 'B', 1)], moves, 1, allow_six_shape=True)[1:], (10, 10))

    def test_tie_enumeration(self):
        # The same A-C-B walk has two encodings. A-D-B is a second walk.
        graph = {'A': {'B': 1, 'C': 1, 'D': 1}, 'B': {'A': 1, 'C': 1, 'D': 1},
                 'C': {'A': 1, 'B': 1}, 'D': {'A': 1, 'B': 1}}
        moves = [Move('rail', (u, v), (u, v)) for u in graph for v in graph[u]]
        through = Move('through', ('A', 'C', 'B'), ('A', 'C', 'B'))
        moves.extend([through, through.reverse()])
        pairs = [('A', 'B', 1)]
        solutions = list(ranked_routes(graph, pairs, iter(moves), workers=1))
        self.assertEqual([(d, b) for _, d, b in solutions], [(2, 2)] * 3 + [(1, 1)])
        self.assertCountEqual([tuple(s for m in route for s in m.ridden[1:]) for route, _, _ in solutions[:3]],
                              [('C', 'A'), ('C', 'A'), ('D', 'A')])

        # A-B is a common approach. Both directions of B-C-D-B must survive.
        graph = {'A': {'B': 1}, 'B': {'A': 1, 'C': 1, 'D': 1},
                 'C': {'B': 1, 'D': 1}, 'D': {'C': 1, 'B': 1}}
        moves = [Move('rail', (u, v), (u, v)) for u in graph for v in graph[u]]
        solutions = list(ranked_routes(graph, [('A', 'B', 1)], moves, workers=1, terminal_closure=True))
        self.assertEqual([(d, b) for _, d, b in solutions], [(4, 4)] * 2)
        self.assertCountEqual([tuple(m.logical[-1] for m in route) for route, _, _ in solutions],
                              [('B', 'C', 'D', 'B'), ('B', 'D', 'C', 'B')])

    def test_optional_six_shape_can_choose_an_open_path(self):
        graph = {'A': {'B': 1, 'C': 4}, 'B': {'A': 1, 'C': 5}, 'C': {'A': 4, 'B': 5}}
        moves = [Move('rail', (u, v), (u, v)) for u in graph for v in graph[u]]
        for allow in (False, True):
            route, score, bound = optimize(graph, [('A', 'B', 1)], moves, 1, allow_six_shape=allow)
            self.assertEqual(len(route), 2)
            self.assertEqual((score, bound), (9, 9))

        # Both classes feasible. The most valuable path ends away from the circuit.
        graph['C']['D'] = 1
        graph['D'] = {'C': 1, 'B': 1}
        graph['B']['D'] = 1
        graph['B']['E'] = 20
        graph['E'] = {'B': 20}
        moves = [Move('rail', (u, v), (u, v)) for u in graph for v in graph[u]]
        pairs = [('A', 'B', 1), ('A', 'E', 1)]
        self.assertEqual(optimize(graph, pairs, moves, 1, terminal_closure=True)[1], 8)
        self.assertEqual(optimize(graph, pairs, moves, 1, allow_six_shape=True)[1], 29)

    def test_turnbacks_at_movement_boundaries(self):
        graph = {'A': {'B': 1}, 'B': {'A': 1, 'C': 2}, 'C': {'B': 2, 'D': 1}, 'D': {'C': 1}}
        moves = [Move('rail', (u, v), (u, v)) for u in graph for v in graph[u]]
        excursion = Move('excursion', ('A', 'B'), ('A', 'B', 'C', 'B'))
        moves.extend((excursion, excursion.reverse()))
        # The reversal at C belongs to the excursion, so a trip ending at B
        # can use it. Continuing from B back to C would create a second turn.
        for end, expected in [('B', 5), ('D', 4)]:
            pairs = [('A', end, 1)]
            self.assertEqual(brute(graph, pairs, moves, False), expected)
            self.assertEqual(optimize(graph, pairs, moves, 1)[1:], (expected, expected))

    def test_rejects_former_relaxed_tsurumi_route(self):
        path = ROOT / 'tests/fixtures/rejected-tsurumi-1062.3.json'
        result = json.loads(path.read_text())
        graph = load_network()
        for allow_six_shape in (False, True):
            with self.assertRaisesRegex(ValueError, 'unauthorized reversal at 鶴見 back toward 新子安'):
                verify(dict(result, allow_six_shape=allow_six_shape), graph)

    def test_every_saved_witness(self):
        graph = load_network()
        for witness in (ROOT / 'results').glob('tokyo-*.json'):
            data = json.loads(witness.read_text())
            self.assertEqual(verify(data,graph),data['objective'])
            if data.get('allow_six_shape') and data['canonical'][-1] in data['canonical'][1:-1]:
                with self.assertRaises(ValueError):
                    verify(dict(data, allow_six_shape=False), graph)
            data['objective'] += 1
            with self.assertRaises(ValueError):
                verify(data,graph)


if __name__ == '__main__':
    unittest.main()
