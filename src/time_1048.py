"""Nondominated New Year timings for the fixed 1048.1 operating-km route."""

import argparse
import csv
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby

from fetch_new_year import update_boarding_sources
from new_year_destinations import destination_label
from new_year_trains import ROOT, SERVICE_NAMES, SPANS, WALK, Run, load_runs, overnight_stations

# Change allowances in minutes, assumed for the calculation. Staying aboard a
# scheduled train within a run needs no change time.
CHANGE = {
    2: 3,
    6: 7,
    9: 3,
    11: 5,
    15: 5,
    19: 5,
    21: 3,
    27: 5,
    31: 5,
    45: 4,
    52: 4,
    58: 4,
    62: 4,
    77: 5,
    86: 5,
    169: 4,
    186: 13,  # 東京, 京葉 ↔ 総武快速. Jorudan's platform guides in NEW_YEAR_2026.md.
    189: 4,
    192: 4,
    193: 4,
    194: 2,
    202: 5,
    209: 3,
    210: 5,
    214: 4,
    220: 10,
    225: 5,
    236: 4,
    239: 4,
    256: 4,
    260: 5,
    263: 4,
    268: 4,
    273: 2,
    278: 4,
    283: 6,
    301: 4,
    322: 5,
    337: 3,
    351: 3,
    353: 3,
}


def display(t):
    return f'{t % 1440 // 60:02d}:{t % 60:02d}' + (f'+{t // 1440}' if t >= 1440 else '')


@dataclass(slots=True)
class Leg:
    run: Run
    start: int
    dep: int
    end: int
    arr: int
    next: "Leg | None" = None


def allowed_change(pos, a, b):
    # At the Shinjuku turn one of the two trains must pass Yoyogi.
    return pos != 202 or (a in ('658', '628', '102') or b in ('658', '628', '102'))


# Civil minutes since Dec 31 00:00 JST. The window is a timetable assumption.
NIGHT_WINDOW = (1440 + 75, 1440 + 255)
PROFILE_DEFAULT = {'tight': 2, 'relaxed': 3}
with (ROOT / 'data/tokyo-1048-transfer-times.tsv').open() as file:
    TRANSFERS = list(csv.DictReader(file, delimiter='\t'))


def transfer_times(profile):
    times = {}
    for row in TRANSFERS:
        for pos in map(int, row['positions'].split(',')):
            if WALK[pos] != row['station']:
                raise ValueError(f'Transfer row does not match the station at {pos}')
            at = times.setdefault(pos, {})
            for a in row['first_families'].split(','):
                for b in row['second_families'].split(','):
                    at[a, b] = at[b, a] = int(row[profile])
    return times


WALK_TIMES = {name: transfer_times(name) for name in PROFILE_DEFAULT}


def change_time(pos, a, b, profile='legacy'):
    if profile == 'legacy':
        if a == b and pos not in (15, 202):
            return 1
        return CHANGE.get(pos, 2)
    at = WALK_TIMES[profile].get(pos)
    if at:
        return at.get((a, b), at.get(('*', '*'), PROFILE_DEFAULT[profile]))
    return PROFILE_DEFAULT[profile]


# Spans on the saved route that the published six overnight lines can serve.
# Each span uses the regular table's train family for transfer restrictions.
NIGHT = {
    '630': [(9, 15), (15, 31), (192, 193), (202, 210)],
    '623': [(9, 15), (15, 23), (58, 62), (192, 193), (210, 214), (225, 226)],
    '659': [(31, 40), (77, 86), (189, 192), (194, 202)],
    '658': [(40, 45), (260, 263)],
    '213': [(86, 93)],
}


def overnight_bound():
    """Counterfactual zero-time, every-minute services on the listed route spans."""
    for line, spans in NIGHT.items():
        for a, b in spans:
            for t in range(1440, 1801):
                seq = tuple((pos, t, t) for pos in range(a, b + 1))
                yield Run(line + '?', 'BOUND', seq)
                yield Run(line + '?', 'BOUND', seq[::-1])


def family_on_edge(run, a, b):
    if '+' not in run.line:
        return run.line[:3]
    for table in run.line.split('+'):
        if any(lo <= min(a, b) and max(a, b) <= hi for lo, hi in SPANS[table[:3]]):
            return table[:3]
    raise ValueError(f'No timetable for {run.number} between {a} and {b}')


def frontier(runs, reverse=False, zero_change=False, direct_nippori=False, finish=None, *,
             all_departures=False, profile='legacy', edge_finishes=None, closed_wait_window=NIGHT_WINDOW):
    """Minimize final arrival, total station times, then boardings.

    If requested, record the earliest possible finish after riding each edge.
    These suffix times let the forward audit restrict station minima to trips
    that can still make the selected finish.
    """
    size = len(WALK)
    by_station = defaultdict(list)
    night_stations = overnight_stations()
    for train, run in enumerate(runs):
        for i, (pos, arr, dep) in enumerate(run.calls[:-1]):
            if (run.calls[i + 1][0] < pos) == reverse and 0 <= dep < 2880:
                by_station[pos].append((dep, train, run, i))
    start, end = (size - 1, 0) if reverse else (0, size - 1)
    if finish is not None:
        end = finish
    low, high = sorted((start, end))
    order = range(start, end, -1) if reverse else range(start, end)
    schedules = {}

    def waiting_period(pos, minute):
        # The gap from the previous night's service to the morning timetable
        # crosses 03:00. December 30 has no announced overnight service.
        if closed_wait_window and WALK[pos] not in night_stations:
            start, end = closed_wait_window
            return int(minute >= 180) + min(max(minute - start, 0), end - start)
        return int(minute >= 180) + int(minute >= 1620 and WALK[pos] not in night_stations)

    def connection(pos, arrival, incoming):
        if direct_nippori and (8 < pos < 15 or 15 < pos < 22):
            return None
        best = None
        for outgoing, windows in schedules[pos].items():
            if not allowed_change(pos, incoming, outgoing):
                continue
            margin = 0 if zero_change else change_time(pos, incoming, outgoing, profile)
            for times, labels in windows:
                j = bisect_left(times, arrival + margin)
                if j == len(times):
                    continue
                option = labels[j]
                if waiting_period(pos, option[1].dep) != waiting_period(pos, arrival):
                    continue
                if best is None or option[0] < best[0]:
                    best = option
        return best

    starts = []
    for pos in reversed(order):
        groups = defaultdict(dict)
        for departure, train, run, i in by_station[pos]:
            line = family_on_edge(run, pos, run.calls[i + 1][0])
            best = None
            previous = pos
            station_total = 0
            for target, arrive, _ in run.calls[i + 1 :]:
                if arrive >= 2880 or not low <= target <= high:
                    break
                # At a skipped station the next timed call is the first
                # published confirmation that the train has reached or passed it.
                if profile != 'legacy':
                    station_total += abs(target - previous) * arrive
                incoming = family_on_edge(run, previous, target)
                previous = target
                if target == end:
                    score = (arrive, station_total, 1)
                    onward = None
                else:
                    nxt = connection(target, arrive, incoming)
                    if nxt is None:
                        continue
                    (final, later_total, boardings), onward = nxt
                    score = (final, station_total + later_total, boardings + 1)
                if best is None or score < best[0]:
                    best = (score, Leg(run, pos, departure, target, arrive, onward))
            if best is None:
                continue
            if edge_finishes is not None:
                edge_finishes[train, i] = best[0][0]
            if pos == start and departure < 1440:
                starts.append((departure, *best))
            group = groups[line]
            if departure not in group or best[0] < group[departure][0]:
                group[departure] = best
        schedules[pos] = {}
        for line, group in groups.items():
            times = sorted(group)
            # Split the query index at the overnight closure, so that the
            # best feasible pre-closure departure is also retained.
            for _, departures in groupby(times, key=lambda t: waiting_period(pos, t)):
                window = list(departures)
                labels = [group[t] for t in window]
                for j in range(len(labels) - 2, -1, -1):
                    if labels[j + 1][0] < labels[j][0]:
                        labels[j] = labels[j + 1]
                schedules[pos].setdefault(line, []).append((window, labels))
    seen = 2880
    result = []
    last_departure = None
    for departure, score, itinerary in sorted(starts, key=lambda r: (-r[0], r[1])):
        arrival = score[0]
        if departure == last_departure:
            continue
        last_departure = departure
        if all_departures or arrival < seen:
            result.append((departure, arrival, itinerary))
            seen = arrival
    return result[::-1]


def print_itineraries(runs, args, profile, published):
    if args.zero_change:
        print('\nZERO CHANGE — all transfer allowances set to 0 min')
    elif profile in PROFILE_DEFAULT:
        print(f'\n{profile.upper()} — default {PROFILE_DEFAULT[profile]} min per change of train')
    if args.details and profile in PROFILE_DEFAULT and not args.zero_change:
        print('Minimum minutes for each exception, both directions')
        for row in TRANSFERS:
            print(f"  {row['station']}   {row['change']}   {row[profile]} min")
    for reverse in (False,) if args.keiyo_arrival else (False, True):
        start, end = (WALK[-1], WALK[0]) if reverse else (WALK[0], WALK[-1])
        print(start, '→', '東京 (京葉線)' if args.keiyo_arrival else end)
        for dep, arr, leg in frontier(runs, reverse, args.zero_change, args.direct_nippori,
                                      finish=186 if args.keiyo_arrival else None, profile=profile,
                                      closed_wait_window=args.closed_wait_window):
            print(display(dep), display(arr))
            if args.details:
                while leg:
                    columns = [leg.run.line, leg.run.number, WALK[leg.start], display(leg.dep),
                               WALK[leg.end], display(leg.arr)]
                    tables = leg.run.line.split('+')
                    service = ' → '.join(SERVICE_NAMES[table[:3]] for table in tables)
                    columns.append('· ' + service)
                    if leg.run.service:
                        columns.append(leg.run.service)
                    first_family = family_on_edge(leg.run, leg.start, leg.start + (-1 if reverse else 1))
                    table = next(table for table in tables if table[:3] == first_family)
                    columns.append(destination_label(table, leg.run.number, WALK[leg.start], leg.dep))
                    if leg.run.number != 'BOUND' and not any(
                        (t, n, WALK[leg.end], leg.arr) in published
                        for t in tables for n in leg.run.number.split('/')
                    ):
                        columns.append('［着未掲載・発時刻を表示］')
                    print(' ', *columns)
                    nxt = leg.next
                    if nxt and profile != 'legacy':
                        pos = nxt.start
                        step = -1 if reverse else 1
                        a = family_on_edge(leg.run, pos - step, pos)
                        b = family_on_edge(nxt.run, pos, pos + step)
                        walk = 0 if args.zero_change else change_time(pos, a, b, profile)
                        if args.closed_wait_window is None:
                            night = leg.arr < 1620 <= nxt.dep
                        else:
                            lo, hi = args.closed_wait_window
                            night = max(lo, leg.arr) < min(hi, nxt.dep)
                        overnight = ' overnight wait' if night else ''
                        gap = nxt.dep - leg.arr
                        print(f'    {WALK[pos]}{overnight} · {gap} min available / {walk} min required / {gap - walk} min spare')
                    leg = nxt


def add_waiting_options(parser):
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--six-sections-window', dest='closed_wait_window', action='store_const',
                         const=NIGHT_WINDOW, help='use the default 01:15–04:15 six-section waiting rule')
    options.add_argument('--legacy-0300', dest='closed_wait_window', action='store_const', const=None,
                         help='reproduce the former rule checking only waits that cross 03:00')
    parser.set_defaults(closed_wait_window=NIGHT_WINDOW)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--details', action='store_true')
    add_waiting_options(parser)
    parser.add_argument('--profile', choices=['both', *PROFILE_DEFAULT, 'legacy'], default='both',
                        help='transfer-time settings (default: both tight and relaxed)')
    parser.add_argument('--zero-change', action='store_true', help='ignore walking time at interchanges')
    parser.add_argument(
        '--bound-overnight',
        action='store_true',
        help='historical sensitivity check adding hypothetical instantaneous night trains',
    )
    parser.add_argument(
        '--direct-nippori',
        action='store_true',
        help='stay aboard between Mikawashima and Tokyo and between Tokyo and Nishi-Nippori',
    )
    parser.add_argument(
        '--keiyo-arrival',
        action='store_true',
        help='audit the forward prefix through the second Tokyo arrival',
    )
    args = parser.parse_args()
    published = set() if args.details else None
    runs = load_runs(published)
    if args.bound_overnight:
        print('Optimistic bound with hypothetical instantaneous night service')
        runs.extend(overnight_bound())
    if args.details and args.profile != 'legacy':
        print('1,048.1 km · 31 December 2026 → 1 January 2027 · Japan Standard Time')
        print('December 2026 timetable. +1 means 1 January. Ordinary cars, no supplement.')
        print('Each ride shows JR timetable ID, train number, boarding and alighting station and time, service and signed destination. 山手線 shows its loop direction.')
        print('Boarding times are departures and alighting times are arrivals. ［着未掲載・発時刻を表示］ marks a departure used as an arrival bound.')
        print('A slash joins train numbers on a through ride. Stay on board. Changes show scheduled gaps.')
        if args.closed_wait_window:
            print('Any platform wait during 01:15–04:15 on January 1 must be on an announced all-night section.')
        else:
            print('A wait crossing 03:00 on January 1 must be on an announced all-night section.')
        print('Includes JR East’s dated December 11 timetable snapshot for the six overnight sections.')
    profiles = list(PROFILE_DEFAULT) if args.profile == 'both' else [args.profile]
    for profile in profiles[:1] if args.zero_change else profiles:
        print_itineraries(runs, args, profile, published)
    if args.details:
        update_boarding_sources()


if __name__ == '__main__':
    main()
