import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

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
from time_1048 import allowed_change, change_time, family_on_edge, frontier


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
        known = {}
        for run in self.runs:
            known.setdefault((run.line, run.number), []).append(run)
        self.assertIn(('706u2', '765H/764E'), known)
        with (CACHE / 'endpoint-checks.tsv').open() as file:
            arrivals = {
                (e['from'], e['to'], minute(e['dep']), minute(e['planner_arrival']))
                for e in csv.DictReader(file, delimiter='\t')
            }
        name = 'new-year-2026-itineraries.txt'
        last_start = last_dep = first = None
        start = target = position = announced_arrival = previous_arr = incoming = None
        for row in (ROOT / 'results' / name).read_text().splitlines() + ['END']:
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
            table, num, origin, departure, dest, arrival = row.split()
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
                self.assertGreaterEqual(dep - previous_arr, change_time(position, incoming, outgoing))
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
