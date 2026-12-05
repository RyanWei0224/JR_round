"""Check the backward timetable search by propagating all first trains forward."""

from argparse import ArgumentParser
from bisect import bisect_right
from collections import defaultdict
from datetime import time
from itertools import accumulate
from operator import or_

from new_year_trains import WALK, load_runs, overnight_stations
from time_1048 import PROFILE_DEFAULT, allowed_change, change_time, display, family_on_edge, frontier


def forward_arrivals(runs, reverse, checkpoints, zero_change=False, *, profile='legacy'):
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
    first = sorted({dep for _, _, dep, _, _, _ in boards[origin] if dep < 1440})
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
    return answer


def efficient(starts):
    output = []
    for dep, arr in sorted(starts.items(), reverse=True):
        if not output or arr < output[-1][1]:
            output.append((dep, arr))
    return output[::-1]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=[*PROFILE_DEFAULT, 'legacy'], default='legacy')
    parser.add_argument('--zero-change', action='store_true', help='also admit instantaneous transfers')
    parser.add_argument('--departure', type=time.fromisoformat, metavar='HH:MM',
                        help='show the arrival for this exact first departure, including a dominated one')
    args = parser.parse_args()
    runs = load_runs()
    for reverse in (False, True):
        end = 0 if reverse else len(WALK) - 1
        checkpoints = [end]
        if reverse:
            checkpoints = [WALK.index(s) for s in ('木更津', '安房鴨川', '成田')] + [end]
        at = forward_arrivals(runs, reverse, checkpoints, args.zero_change, profile=args.profile)
        for pos in checkpoints:
            backward = frontier(runs, reverse, zero_change=args.zero_change, finish=pos,
                                all_departures=True, profile=args.profile)
            if at[pos] != {d: a for d, a, _ in backward}:
                raise RuntimeError(f'{WALK[pos]}: forward and backward arrivals differ')
            pairs = efficient(at[pos])
            if args.departure is not None:
                dep = args.departure.hour * 60 + args.departure.minute
                pairs = [(dep, at[pos][dep])] if dep in at[pos] else []
            times = ' '.join(f'{display(d)}/{display(a)}' for d, a in pairs)
            print(WALK[-1 if reverse else 0], '→', WALK[pos], times or 'no reachable arrival')


if __name__ == '__main__':
    main()
