import csv
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from audit_new_year import efficient, forward_arrivals
from new_year_trains import (
    BASE_DATE,
    CACHE,
    ROOT,
    WALK,
    Run,
    load_runs,
    operates,
    overnight_stations,
)
from time_1048 import PROFILE_DEFAULT, allowed_change, change_time, family_on_edge, frontier


def minute(text):
    clock, _, day = text.partition('+')
    hour, mins = map(int, clock.split(':'))
    return int(day or 0) * 1440 + hour * 60 + mins


class NewYearTimetable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = load_runs()

    def test_calendar_and_dominance(self):
        self.assertTrue(operates('時変 12月30・31日・1月2日はこの時刻に変更', BASE_DATE))
        self.assertFalse(operates('時変 12月30・31日・1月2日はこの時刻に変更', BASE_DATE + 1))
        self.assertFalse(operates('◆ 1月1日は運休', BASE_DATE + 1))
        self.assertTrue(operates('◆ 12月30日～1月3日運転', BASE_DATE + 1))
        end = len(WALK) - 1
        runs = [
            Run('641', str(dep), ((0, dep, dep), (end, arr, arr)))
            for dep, arr in [(360, 500), (370, 500), (380, 510), (390, 505)]
        ]
        self.assertEqual([(d, a) for d, a, _ in frontier(runs)], [(370, 500), (390, 505)])
        self.assertFalse(allowed_change(202, '630', '659'))
        self.assertTrue(allowed_change(202, '628', '659'))

    def test_saved_connections(self):
        self.replay_connections('new-year-2026-itineraries.txt', 'legacy')
        self.replay_connections('new-year-2026-transfer-profiles.txt', 'tight')

    def replay_connections(self, name, profile):
        known = {}
        for run in self.runs:
            known.setdefault((run.line, run.number), []).append(run)
        self.assertIn(('706u2', '765H/764E'), known)
        with (CACHE / 'endpoint-checks.tsv').open() as file:
            arrivals = {
                (e['from'], e['to'], minute(e['dep']), minute(e['planner_arrival']))
                for e in csv.DictReader(file, delimiter='\t')
            }
        last_start = last_dep = first = None
        start = target = position = announced_arrival = previous_arr = incoming = None
        for row in (ROOT / 'results' / name).read_text().splitlines() + ['END']:
            if row.startswith(('TIGHT —', 'RELAXED —')):
                profile = row.split()[0].lower()
            if not re.match(r'^(END$|馬橋 →|北小金 →|\d\d:\d\d |  \d{3}[ud]2[ +])', row):
                continue
            if not row.startswith(' '):
                if previous_arr is not None:
                    self.assertEqual((position, previous_arr), (target, announced_arrival))
                    self.assertIn((last_start, WALK[target], last_dep % 1440, previous_arr % 1440), arrivals)
                previous_arr = incoming = None
                if row == 'END':
                    break
                if '→' in row:
                    start, target = (0, len(WALK) - 1) if row.startswith('馬橋') else (len(WALK) - 1, 0)
                else:
                    first, announced_arrival = map(minute, row.split())
                    position = start
                continue
            table, num, origin, departure, dest, arrival = row.split()[:6]
            dep, arr = minute(departure), minute(arrival)
            self.assertEqual(WALK[position], origin)
            choices = []
            for run in known[table, num]:
                for i, (p, _, d) in enumerate(run.calls[:-1]):
                    if (p, d) == (position, dep):
                        choices.extend(
                            (run, i, j)
                            for j in range(i + 1, len(run.calls))
                            if WALK[run.calls[j][0]] == dest and run.calls[j][1] == arr
                        )
            self.assertTrue(choices, row)
            run, i, j = choices[0]
            outgoing = family_on_edge(run, position, run.calls[i + 1][0])
            if previous_arr is None:
                self.assertEqual(dep, first)
            else:
                self.assertTrue(allowed_change(position, incoming, outgoing))
                self.assertGreaterEqual(dep - previous_arr, change_time(position, incoming, outgoing, profile))
                if previous_arr < minute('03:00+1') <= dep:
                    self.assertIn(origin, overnight_stations())
            incoming = family_on_edge(run, run.calls[j - 1][0], run.calls[j][0])
            last_start, last_dep, previous_arr = origin, dep, arr
            next_pos = run.calls[j][0]
            self.assertEqual(next_pos > position, target > start)
            position = next_pos

    def test_printed_pairs_include_every_efficient_start(self):
        path = ROOT / 'results/new-year-2026-itineraries.txt'
        saved = [
            tuple(map(minute, row.split())) for row in path.read_text().splitlines() if row[:1].isdigit()
        ]
        pairs = [(d, a) for rev in (False, True) for d, a, _ in frontier(self.runs, reverse=rev)]
        self.assertEqual(pairs, saved)

    def test_transfer_profiles_and_saved_timings(self):
        text = (ROOT / 'results/new-year-2026-transfer-profiles.txt').read_text()
        for profile, default in PROFILE_DEFAULT.items():
            with self.subTest(profile=profile):
                self.assertEqual(change_time(273, '706', '706', profile), default)
                self.assertEqual(change_time(186, '222', '222', profile), default)
                self.assertEqual(change_time(186, '222', '624', profile), 7 if profile == 'tight' else 13)
                self.assertEqual(change_time(15, '630', '630', profile), 2 if profile == 'tight' else 4)
                self.assertEqual(change_time(283, '238', '628', profile), 3 if profile == 'tight' else 6)
                section = text.split(profile.upper() + ' —')[1].split('RELAXED —')[0]
                saved = [tuple(map(minute, line.split())) for line in section.splitlines()
                         if re.match(r'^\d\d:\d\d ', line)]
                independently_found = []
                for reverse in (False, True):
                    end = 0 if reverse else len(WALK) - 1
                    arrivals = forward_arrivals(self.runs, reverse, [end], profile=profile)[end]
                    independently_found.extend(efficient(arrivals))
                self.assertEqual(independently_found, saved)

    def test_overnight_wait_requires_a_station_on_a_published_section(self):
        night = overnight_stations()
        for name in ('橋本', '木更津', '東千葉', '拝島'):
            self.assertNotIn(name, night)
        for name in ('大船', '立川', '東京', '横浜', '大崎'):
            self.assertIn(name, night)
        end = len(WALK) - 1
        for name in ('橋本', '木更津', '立川'):
            pos = WALK.index(name)
            runs = [
                Run('641', 'first', ((0, 400, 400), (pos, 1479, 1479))),
                Run('641', 'next', ((pos, 1726, 1726), (end, 1900, 1900))),
            ]
            self.assertEqual(bool(frontier(runs)), name == '立川')

    def test_can_get_off_and_wait_at_narita_while_train_continues(self):
        start, narita, matsudo = len(WALK) - 1, WALK.index('成田'), WALK.index('松戸')
        self.assertIn('成田', overnight_stations())
        # Staying on the first train or boarding the evening departure strands
        # the passenger at 松戸. Only remaining at 成田 gives a complete journey.
        runs = [
            Run('213', 'first', ((start, 358, 358), (narita, 1470, 1471), (matsudo, 1540, 1540))),
            Run('213', 'evening', ((narita, 1485, 1485), (matsudo, 1550, 1550))),
            Run('213', 'morning', ((narita, 1764, 1764), (matsudo, 1830, 1830))),
            Run('641', 'finish', ((matsudo, 1840, 1840), (0, 1850, 1850))),
        ]
        pairs = frontier(runs, reverse=True)
        self.assertEqual([(d, a) for d, a, _ in pairs], [(358, 1850)])
        first = pairs[0][2]
        self.assertEqual((first.end, first.next.run.number), (narita, 'morning'))
        self.assertEqual(forward_arrivals(runs, True, [0])[0], {358: 1850})

    def test_forward_search_matches_both_published_frontiers(self):
        for reverse in (False, True):
            end = 0 if reverse else len(WALK) - 1
            arrivals = forward_arrivals(self.runs, reverse, [end])[end]
            all_starts = frontier(self.runs, reverse, all_departures=True)
            self.assertEqual(arrivals, {d: a for d, a, _ in all_starts})
            self.assertEqual(efficient(arrivals), [(d, a) for d, a, _ in frontier(self.runs, reverse)])
            if reverse:
                self.assertEqual(arrivals[minute('05:58')], minute('20:06+1'))

    def test_yamanote_same_minute_continuation_and_osaki_terminator(self):
        joined = [r for r in self.runs if r.line == '630u2' and r.number == '706G/806G']
        osaki = WALK.index('大崎')
        self.assertTrue(any((osaki, 522, 522) in r.calls for r in joined))
        self.assertFalse(any(r.number.startswith('2364G/') for r in self.runs))
