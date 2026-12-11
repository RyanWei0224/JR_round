"""Check the backward timetable search by propagating all first trains forward."""

import csv
import sys
from argparse import ArgumentParser
from bisect import bisect_right
from collections import defaultdict
from datetime import time
from itertools import accumulate
from operator import or_

from new_year_trains import WALK, load_runs, overnight_stations
from time_1048 import NIGHT_WINDOW, PROFILE_DEFAULT, add_waiting_options, allowed_change, change_time, display, family_on_edge, frontier


def forward_arrivals(runs, reverse, checkpoints, zero_change=False, *, profile='legacy',
                     first_departures=None, on_edge=None, closed_wait_window=NIGHT_WINDOW):
    """For each requested station, return each first departure's earliest arrival."""
    origin = len(WALK) - 1 if reverse else 0
    stations = range(len(WALK) - 1, -1, -1) if reverse else range(len(WALK))
    night = overnight_stations()
    boards = defaultdict(list)
    for train, run in enumerate(runs):
        for i, ((pos, _, departure), (dest, arrival, _)) in enumerate(zip(run.calls, run.calls[1:])):
            if (dest < pos) == reverse and 0 <= departure <= arrival < 2880:
                family = family_on_edge(run, pos, dest)
                boards[pos].append((train, i, departure, dest, arrival, family))

    # A bit denotes an actual first departure. Never discard a slow start merely
    # because another start got to the same intermediate station earlier.
    first = (sorted({dep for _, _, dep, _, _, _ in boards[origin] if dep < 1440})
             if first_departures is None else first_departures)
    starts = {dep: 1 << i for i, dep in enumerate(first)}
    onboard = {}
    arrivals = defaultdict(list)
    answer = {}
    for pos in stations:
        history = defaultdict(list)
        earliest = {}
        seen = 0
        closed_overnight = WALK[pos] not in night

        def period(t):
            if t < 180:
                return -1
            if closed_overnight and closed_wait_window:
                # A positive platform wait may end at closure or start at
                # reopening. Each minute inside is isolated. Onboard rides
                # bypass this transfer lookup entirely.
                start, end = closed_wait_window
                return min(max(t - start, 0), end - start)
            return int(closed_overnight and t >= 1620)

        for arrival, incoming, mask in sorted(arrivals.pop(pos, [])):
            history[incoming, period(arrival)].append((arrival, mask))
            if pos in checkpoints:
                newly_reached = mask & ~seen
                seen |= mask
                while newly_reached:
                    bit = newly_reached & -newly_reached
                    earliest[first[bit.bit_length() - 1]] = arrival
                    newly_reached ^= bit
        if pos in checkpoints:
            answer[pos] = earliest

        windows = defaultdict(list)
        for (incoming, interval), events in history.items():
            times, masks = zip(*events)
            windows[interval].append((incoming, times, list(accumulate(masks, or_))))
        for train, i, dep, dest, arr, outgoing in boards[pos]:
            mask = onboard.pop((train, i), 0)
            if pos == origin:
                mask |= starts.get(dep, 0)
            for incoming, times, masks in windows[period(dep)]:
                if allowed_change(pos, incoming, outgoing):
                    walk = 0 if zero_change else change_time(pos, incoming, outgoing, profile)
                    j = bisect_right(times, dep - walk)
                    if j:
                        mask |= masks[j - 1]
            if mask:
                onboard[train, i + 1] = mask
                arrivals[dest].append((arr, outgoing, mask))
                if on_edge is not None:
                    on_edge(train, i, pos, dest, arr, mask)
    return answer


def efficient(starts):
    output = []
    for dep, arr in sorted(starts.items(), reverse=True):
        if not output or arr < output[-1][1]:
            output.append((dep, arr))
    return output[::-1]


def station_times(runs, reverse, profile, departure=None, zero_change=False, *, closed_wait_window=NIGHT_WINDOW):
    """Compare a single rideable plan with the individual minima at the same start and finish."""
    suffix = {}
    trips = frontier(runs, reverse, zero_change=zero_change, profile=profile,
                    all_departures=departure is not None, edge_finishes=suffix, closed_wait_window=closed_wait_window)
    if departure is not None:
        trips = [trip for trip in trips if trip[0] == departure]
    starts = [dep for dep, _, _ in trips]
    origin, end = (len(WALK) - 1, 0) if reverse else (0, len(WALK) - 1)
    step = -1 if reverse else 1
    earliest = [[2880] * len(WALK) for _ in trips]

    def consider_edge(train, i, pos, dest, arr, mask):
        finish = suffix.get((train, i))
        if finish is None:
            return
        while mask:
            bit = mask & -mask
            k = bit.bit_length() - 1
            mask ^= bit
            if finish == trips[k][1]:
                times = earliest[k]
                for p in range(pos + step, dest + step, step):
                    times[p] = min(times[p], arr)

    checked = forward_arrivals(runs, reverse, [end], zero_change=zero_change, profile=profile,
                               first_departures=starts, on_edge=consider_edge, closed_wait_window=closed_wait_window)
    for k, (dep, finish, leg) in enumerate(trips):
        if checked[end][dep] != finish:
            raise ValueError('Forward and backward searches disagree on the finish')
        prefix = ('zero-change' if zero_change else profile, WALK[origin], display(dep), WALK[end], display(finish))
        yield (*prefix, origin, WALK[origin], 'depart', leg.run.number, display(dep), display(dep), 0)
        while leg:
            i = next(i for i, call in enumerate(leg.run.calls) if call[0] == leg.start)
            previous = leg.start
            for dest, arr, _ in leg.run.calls[i + 1:]:
                for p in range(previous + step, dest + step, step):
                    best = earliest[k][p]
                    if best > arr:
                        raise ValueError(f'Forward audit missed the saved ride at {WALK[p]}')
                    event = 'arrival' if p == dest else 'passed by'
                    yield (*prefix, p, WALK[p], event, leg.run.number, display(arr), display(best), arr - best)
                if dest == leg.end:
                    break
                previous = dest
            leg = leg.next


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=[*PROFILE_DEFAULT, 'legacy'])
    parser.add_argument('--station-times', action='store_true',
                        help='print a TSV comparing every stop and pass-through (default: tight and relaxed)')
    parser.add_argument('--zero-change', action='store_true', help='also admit instantaneous transfers')
    parser.add_argument('--departure', type=time.fromisoformat, metavar='HH:MM',
                        help='show the arrival for this exact first departure, including a dominated one')
    add_waiting_options(parser)
    args = parser.parse_args()
    runs = load_runs()
    dep = args.departure.hour * 60 + args.departure.minute if args.departure is not None else None
    if args.station_times:
        writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
        writer.writerow(('profile', 'origin', 'departure', 'destination', 'finish', 'route_index', 'station',
                         'event', 'train', 'scheduled_time', 'earliest_with_same_finish', 'minutes_later'))
        profiles = [args.profile] if args.profile else list(PROFILE_DEFAULT)
        for profile in profiles[:1] if args.zero_change else profiles:
            for reverse in (False, True):
                writer.writerows(station_times(runs, reverse, profile, dep, args.zero_change,
                                               closed_wait_window=args.closed_wait_window))
        return
    profile = args.profile or 'legacy'
    for reverse in (False, True):
        end = 0 if reverse else len(WALK) - 1
        checkpoints = [end]
        if reverse:
            checkpoints = [WALK.index(s) for s in ('木更津', '安房鴨川', '成田')] + [end]
        at = forward_arrivals(runs, reverse, checkpoints, args.zero_change, profile=profile,
                              closed_wait_window=args.closed_wait_window)
        for pos in checkpoints:
            backward = frontier(runs, reverse, zero_change=args.zero_change, finish=pos,
                                all_departures=True, profile=profile, closed_wait_window=args.closed_wait_window)
            if at[pos] != {d: a for d, a, _ in backward}:
                raise RuntimeError(f'{WALK[pos]}: forward and backward arrivals differ')
            pairs = efficient(at[pos])
            if dep is not None:
                pairs = [(dep, at[pos][dep])] if dep in at[pos] else []
            times = ' '.join(f'{display(d)}/{display(a)}' for d, a in pairs)
            print(WALK[-1 if reverse else 0], '→', WALK[pos], times or 'no reachable arrival')


if __name__ == '__main__':
    main()
