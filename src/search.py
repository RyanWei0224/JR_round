"""Single-path integer optimization. A move can cover several tariff stations."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import chain, pairwise, product

from tokyo import ROOT, length

PROFILES = ('simple', 'registered', 'exclusive', 'relaxed', 'terminal')
KANDA_POLICIES = ('regular', 'hypothetical')


@dataclass(frozen=True)
class Move:
    name: str
    logical: tuple[str, ...]
    ridden: tuple[str, ...]
    instruction: str = ''
    endpoint: str = '-'

    def reverse(self):
        return Move(self.name, self.logical[::-1], self.ridden[::-1],
                    self.instruction, self.endpoint)


HYPOTHETICAL_KANDA = Move('hypothetical-kanda', ('御茶ノ水', '神田', '秋葉原'),
                          ('御茶ノ水', '神田', '東京', '神田', '秋葉原'),
                          'Assume a qualifying Kanda skip with boarding or alighting at the nearest branch stations')


# These nominal edges have no train calling at the two named stations in turn.
# The through moves in the data file reserve all canonical intermediate stations.
NO_PLATFORM = {frozenset(edge) for edge in [
    ('日暮里', '尾久'), ('武蔵白石', '大川'),
    ('鶴見', '新川崎'), ('鶴見', '羽沢横浜国大')]}


def records(name):
    for row in (ROOT / 'data' / name).read_text().splitlines():
        if row and not row.startswith('#'):
            yield row.split('\t')


def build_moves(graph, profile, kanda='regular'):
    if kanda not in KANDA_POLICIES:
        raise ValueError(f'Unknown Kanda policy: {kanda}')
    moves = []
    for a in sorted(graph):
        for b in sorted(graph[a]):
            if a >= b or (profile != 'simple' and frozenset((a, b)) in NO_PLATFORM):
                continue
            moves.append(Move('rail', (a, b), (a, b)))
    if profile != 'simple':
        rows = records('tokyo-movements.tsv')
        if profile == 'relaxed':
            rows = chain(rows, records('tokyo-sensitivity.tsv'))
        for name, seq, walk, info, endpoint in rows:
            logical = tuple(seq.split())
            ridden = logical if walk == '=' else tuple(walk.split())
            moves.append(Move(name, logical, ridden, info, endpoint))
        # Both sides must match one clause. A literal station without a
        # directional "beyond" is used conservatively as a ticket endpoint.
        for approach, exit_row in product(records('tsurumi-approaches.tsv'),
                                          records('tsurumi-exits.tsv')):
            side, canonical_in, riding_in, origin_guard = approach
            article, dest, canonical_out, riding_out, dest_guard = exit_row
            logical = tuple((canonical_in + ' ' + canonical_out).split())
            ridden = tuple((riding_in + ' ' + riding_out).split())
            guards = '+'.join(s for s in (origin_guard, dest_guard) if s != '-')
            transfer = 'Change at Yokohama'
            if dest == 'hazawa':
                transfer += ' and Musashi-Kosugi'
            moves.append(Move(f'{article}-{side}-{dest}', logical, ridden, transfer, guards or '-'))
    if profile == 'relaxed':
        # This sensitivity grants Article 160-2 endpoint conditions on
        # subjourneys too. It is not used to certify passenger eligibility.
        moves = [Move(m.name, m.logical, m.ridden, m.instruction)
                 if m.name.startswith('160-2.') else m for m in moves]
    if kanda == 'hypothetical':
        moves.append(HYPOTHETICAL_KANDA)
    for move in moves:
        p, w = move.logical, move.ridden
        if len(p) < 2 or len(set(p)) != len(p) or (p[0], p[-1]) != (w[0], w[-1]):
            raise ValueError(f'Invalid movement {move.name}')
        length(graph, p)
        length(graph, w)
    return [m for move in moves for m in (move, move.reverse())]


def optimize(graph, pairs, moves, workers=4, exclusive=False, terminal_closure=False,
             allow_six_shape=False):
    # The optional case is a union of two disjoint classes. In particular a
    # winning simple path can be longer than every circuit-closing path.
    shapes = (False, True) if allow_six_shape and not terminal_closure else (terminal_closure,)
    pairs = tuple(pairs)
    moves = tuple(moves)
    results = []
    for closed in shapes:
        result = next(ranked_routes(graph, pairs, moves, workers, exclusive, closed), None)
        if result is not None:
            results.append(result)
    if not results:
        raise RuntimeError('No feasible route in the selected model')
    return max(results, key=lambda result: result[1])


def ranked_routes(graph, pairs, moves, workers=4, exclusive=False, terminal_closure=False):
    """Yield distinct movement selections by descending distance for one route shape."""
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    index = {s: i for i, s in enumerate(sorted(graph))}
    idle = {s: model.new_bool_var('') for s in graph}
    arcs = [(index[s], index[s], skip) for s, skip in idle.items()]
    # For a six-shaped route, a second vertex represents the final arrival.
    finish_vertex = len(index)
    tickets = []
    endpoint_tickets = defaultdict(list)
    destination_tickets = defaultdict(list)
    moves = tuple(moves)
    available = set(moves)
    symmetric = not terminal_closure and all(move.reverse() in available for move in moves)
    for a, b, _ in pairs:
        directions = [(a, b)] if symmetric else [(a, b), (b, a)]
        for end, start in directions:
            if terminal_closure and len(graph[end]) < 3:
                continue  # Two visits at a distinct destination consume three different sections.
            ticket = model.new_bool_var('')
            tickets.append((ticket, end, start))
            endpoint_tickets[end].append(ticket)
            endpoint_tickets[start].append(ticket)
            destination_tickets[end].append(ticket)
            arcs.append((finish_vertex if terminal_closure else index[end], index[start], ticket))
    if not tickets:
        return
    model.add_exactly_one(t for t, _, _ in tickets)

    used_moves = []
    interiors = defaultdict(list)
    off_route = defaultdict(list)
    sections = defaultdict(list)
    final_arrivals = defaultdict(list)
    arrivals = defaultdict(list)
    departures = defaultdict(list)
    objective = []
    for move in moves:
        start, end = move.logical[0], move.logical[-1]
        reserved = set(move.logical[1:-1])
        if exclusive:
            reserved.update(set(move.ridden) - set(move.logical))
        targets = [index[end]]
        if terminal_closure and end in destination_tickets:
            targets.append(finish_vertex)
        weight = length(graph, move.ridden)
        for target in targets:
            used = model.new_bool_var('')
            used_moves.append((move, used))
            objective.append(weight * used)
            arcs.append((index[start], target, used))
            for station in reserved:
                interiors[station].append(used)
            if move.endpoint != '-':
                for station in move.endpoint.split('+'):
                    model.add(used <= sum(endpoint_tickets[station]))
            # A permitted turnback is contained in a movement. Compare the
            # actual sections on either side of each join. The final arrival
            # at a six-shaped destination has no onward movement.
            if target != finish_vertex:
                arrivals[end, move.ridden[-2]].append(used)
            departures[start, move.ridden[1]].append(used)
            if terminal_closure:
                if exclusive:
                    for station in set(move.ridden) - set(move.logical):
                        off_route[station].append(used)
                for a, b in pairwise(move.logical):
                    sections[frozenset((a, b))].append(used)
                if target == finish_vertex:
                    final_arrivals[end].append(used)
    # An internal pass-through consumes the station. No second move may pass
    # through it or use it to board/alight. Circuit self-loops mean "idle".
    for station, uses in interiors.items():
        model.add(sum(uses) <= idle[station])

    for side in arrivals.keys() & departures.keys():
        model.add(sum(arrivals[side]) + sum(departures[side]) <= 1)
    if terminal_closure:
        for station, choices in destination_tickets.items():
            chosen_end = sum(choices)
            model.add(sum(final_arrivals[station]) == chosen_end)
            model.add(chosen_end <= 1 - idle[station] + sum(interiors[station]))
            if station in off_route:
                model.add(chosen_end + sum(off_route[station]) <= 1)
        for uses in sections.values():
            model.add_at_most_one(uses)
    model.add_circuit(arcs)
    model.maximize(sum(objective))

    solver = cp_model.CpSolver()
    solver.parameters.num_workers = workers
    while True:
        status = solver.solve(model)
        if status == cp_model.INFEASIBLE:
            return
        if status != cp_model.OPTIMAL:
            raise RuntimeError(f'No proven optimum: {solver.status_name(status)}')
        end, start = next((end, start) for t, end, start in tickets if solver.value(t))
        selected = [(m, used) for m, used in used_moves if solver.value(used)]
        chosen = {m.logical[0]: m for m, _ in selected}
        ordered = []
        position = start
        while position in chosen:
            move = chosen.pop(position)
            ordered.append(move)
            position = move.logical[-1]
        score = sum(length(graph, m.ridden) for m in ordered)
        if chosen or position != end or not (score == solver.objective_value == solver.best_objective_bound):
            raise RuntimeError('Reconstructed route, objective and solver bound disagree')
        yield ordered, score, int(solver.best_objective_bound)
        # A proper superset would have strictly greater distance because every
        # movement has positive weight. It cannot be another remaining route.
        model.add_bool_or(~used for _, used in selected)
