import csv
import gzip
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from new_year_destinations import destination_label
from audit_new_year import efficient, forward_arrivals, station_times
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
        self.assertFalse(operates('臨停 古里停車は12月6日', BASE_DATE))
        self.assertFalse(operates('臨停 偕楽園停車は2月11・13・14・20～28日', BASE_DATE + 1))
        self.assertTrue(operates('臨停 成田停車は1月1～3日', BASE_DATE + 1))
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
                    if (p, d) == (position, dep) and (run.calls[i + 1][0] > p) == (target > start):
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
                if max(previous_arr, minute('01:15+1')) < min(dep, minute('04:15+1')):
                    self.assertIn(origin, overnight_stations())
            incoming = family_on_edge(run, run.calls[j - 1][0], run.calls[j][0])
            last_start, last_dep, previous_arr = origin, dep, arr
            next_pos = run.calls[j][0]
            self.assertEqual(next_pos > position, target > start)
            position = next_pos

    def test_signed_destinations_at_boarding(self):
        self.assertEqual(destination_label('658d2', '767T', '新宿', minute('07:50')), '高尾行')
        self.assertEqual(destination_label('658d2', '765T', '国分寺', minute('08:13')), '青梅行')
        self.assertEqual(destination_label('630u2', '602G', '東京', minute('07:13')),
                         '内回り（上野・池袋方面） 環状運転')
        self.assertEqual(destination_label('630d2', '2309G', '品川', minute('00:38+1')),
                         '外回り（渋谷・新宿方面） 大崎行')

    def test_midnight_and_physical_endpoints_in_export(self):
        def events(table, number, station, service_day='2026-12-31'):
            with gzip.open(CACHE / 'organized' / (table + '.tsv.gz'), 'rt') as file:
                row, = (r for r in csv.DictReader(file, delimiter='\t') if
                        (r['service_date'], r['train'], r['station']) == (service_day, number, station))
            return row['arrival_jst'], row['departure_jst'], row['arrival_source'], row['departure_source']

        self.assertEqual(events('101d2', '739M', '横浜')[:2], ('2026-12-31 23:59', '2027-01-01 00:00'))
        self.assertEqual(events('223d2', '1575M', '茅野')[:3], ('', '2026-12-31 21:42', 'origin'))
        arrival, departure, _, source = events('223d2', '1575M', '上諏訪')
        self.assertEqual((arrival, departure, source), ('2026-12-31 21:49', '', 'terminus'))
        # The generic holiday board contains both the 19:48 and 19:49 arrival variants.
        self.assertEqual(events('240d2', '421M', '内原')[:2], ('2026-12-31 19:48', '2026-12-31 19:49'))
        # JR publishes the 03:00 departure as 27:00 on its Dec 31 service,
        # and the 01:20 departure explicitly on its Jan 1 service.
        self.assertEqual(events('658d2', '9357T', '三鷹')[1], '2027-01-01 03:00')
        self.assertEqual(events('213d2', '9471M', '千葉', '2027-01-01')[1], '2027-01-01 01:20')
        self.assertEqual(events('630u2', '9400G', '秋葉原')[:2], ('2027-01-01 00:42', '2027-01-01 00:43'))
        # Two unrelated night trains share the same working number.
        self.assertEqual(events('623u2', '9154B', '横浜')[:2], ('2027-01-01 01:27', '2027-01-01 01:28'))
        self.assertEqual(events('659u2', '9154B', '吉祥寺')[:2], ('2027-01-01 01:45', '2027-01-01 01:46'))

    def test_all_applicable_events_in_the_snapshot_are_sourced(self):
        with (CACHE / 'organized/coverage.tsv').open() as file:
            totals = {r['table']: r for r in csv.DictReader(file, delimiter='\t')}
        total = totals.pop('TOTAL')
        self.assertEqual(len(totals), 56)
        for row in totals.values():
            self.assertEqual((row['unreported_arrival'], row['unreported_departure']), ('0', '0'))
            self.assertEqual(int(row['rows']), sum(int(row[k]) for k in ('both', 'origin', 'terminus')))
        self.assertEqual(int(total['rows']), sum(int(r['rows']) for r in totals.values()))
        for file in ('new-year-2026-transfer-profiles.txt', 'new-year-2026-itineraries.txt'):
            rides = [r for r in (ROOT / 'results' / file).read_text().splitlines() if re.match(r'^  \d{3}[ud]2', r)]
            self.assertTrue(rides)
            for ride in rides:
                self.assertNotIn('着未掲載', ride)
                self.assertRegex(ride, r'行|環状運転')

    def test_distinct_arrival_and_departure_at_nishi_funabashi(self):
        path = CACHE / 'organized/708d2.tsv.gz'
        with gzip.open(path, 'rt') as f:
            row, = [r for r in csv.DictReader(f, delimiter='\t')
                    if (r['service_date'], r['train'], r['station']) == ('2026-12-31', '903E', '西船橋')]
        self.assertEqual((row['arrival_jst'], row['departure_jst']),
                         ('2026-12-31 10:10', '2026-12-31 10:15'))
        self.assertTrue(row['arrival_source'] and row['departure_source'])
        self.assertTrue(any((77, 610, 615) in r.calls for r in self.runs if r.number == '903E'))
        # The 10:12 local is feasible under the two-minute transfer rule.
        local = next(r for r in self.runs if r.number == '956B' and (77, 612) in
                     {(p, dep) for p, _, dep in r.calls})
        self.assertTrue(any(p == 86 and a == 636 for p, a, _ in local.calls))

    def test_printed_pairs_include_every_efficient_start(self):
        path = ROOT / 'results/new-year-2026-itineraries.txt'
        saved = [
            tuple(map(minute, row.split())) for row in path.read_text().splitlines() if row[:1].isdigit()
        ]
        pairs = [(d, a) for rev in (False, True) for d, a, _ in frontier(self.runs, reverse=rev)]
        self.assertEqual(pairs, saved)

    def test_transfer_profiles_and_saved_timings(self):
        self.assertEqual(PROFILE_DEFAULT, {'tight': 2, 'relaxed': 3})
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

    def test_earlier_intermediate_arrival_wins_a_tied_finish_in_both_directions(self):
        end = len(WALK) - 1
        for reverse in (False, True):
            def train(number, stops):
                return Run('641', number, tuple((end - p if reverse else p, t, t) for p, t in stops))

            runs = [
                train('direct', [(0, 360), (1, 365), (2, 390), (3, 400), (end, 440)]),
                train('express', [(0, 360), (2, 370)]),
                train('local', [(2, 372), (3, 380)]),
                train('finish', [(3, 405), (end, 440)]),
            ]
            [(dep, arr, leg)] = frontier(runs, reverse, profile='tight')
            self.assertEqual((dep, arr), (360, 440))
            self.assertEqual((leg.run.number, leg.next.run.number, leg.next.arr), ('express', 'local', 380))
            rows = list(station_times(runs, reverse, 'tight'))
            self.assertEqual(len(rows), len(WALK))
            # The direct train serves the first stop earlier, but reaching the
            # second and third stops earlier saves more station-minutes overall.
            self.assertEqual(rows[1][7:], ('passed by', 'express', '06:10', '06:05', 5))
            self.assertEqual(rows[2][9:], ('06:10', '06:10', 0))
            self.assertEqual(rows[3][9:], ('06:20', '06:20', 0))
            # A one-minute connection to the local no longer qualifies.
            runs[2] = train('local', [(2, 371), (3, 380)])
            [(dep, arr, leg)] = frontier(runs, reverse, profile='tight')
            self.assertEqual((dep, arr, leg.run.number, leg.next.run.number), (360, 440, 'express', 'direct'))

    def test_station_minimum_must_allow_the_same_finish(self):
        end = len(WALK) - 1
        runs = [
            Run('630', 'early', ((0, 360, 360), (202, 480, 480))),
            Run('658', 'later', ((0, 360, 360), (202, 485, 485))),
            Run('659', 'fast finish', ((202, 500, 500), (end, 550, 550))),
            Run('628', 'slow finish', ((202, 515, 515), (end, 600, 600))),
        ]
        # The 08:00 arrival cannot take the train for the earliest finish:
        # neither of those two trains skips 代々木 at the 新宿 turnback.
        row = list(station_times(runs, False, 'tight'))[202]
        self.assertEqual(row[7:], ('arrival', 'later', '08:05', '08:05', 0))

    def test_shinjuku_special_rapid_overtake(self):
        trip = next(leg for dep, _, leg in frontier(self.runs, profile='tight') if dep == minute('06:34'))
        while WALK[trip.start] != '新宿':
            trip = trip.next
        for number, service, dep, dest, arr in (
            ('767T', '中央特快', '07:50', '国分寺', '08:11'),
            ('765T', '快速', '08:13', '西国分寺', '08:14'),
            ('813E', '普通', '08:17', '武蔵浦和', '08:42'),
        ):
            self.assertEqual((trip.run.number, trip.run.service, trip.dep, WALK[trip.end], trip.arr),
                             (number, service, minute(dep), dest, minute(arr)))
            trip = trip.next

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

    def test_wait_at_haijima_after_0300(self):
        haijima, end = WALK.index('拝島'), len(WALK) - 1
        for arrive, depart, allowed in [(1690, 1741, False), (1695, 1741, True), (1510, 1515, True)]:
            first = (0, 400, 400)
            last = (end, 1900, 1900)
            runs = [Run('641', 'first', (first, (haijima, arrive, arrive))),
                    Run('641', 'second', ((haijima, depart, depart), last))]
            expected = {400: 1900} if allowed else {}
            self.assertEqual(forward_arrivals(runs, False, [end], profile='tight')[end], expected)
            self.assertEqual({d: a for d, a, _ in frontier(runs, profile='tight')}, expected)
            if arrive == 1690:
                self.assertTrue(frontier(runs, profile='tight', closed_wait_window=None))
            through = [Run('641', 'through', (first, (haijima, arrive, depart), last))]
            self.assertEqual(forward_arrivals(through, False, [end])[end], {400: 1900})
            self.assertTrue(frontier(through))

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
                self.assertEqual(arrivals[minute('05:58')], minute('19:45+1'))

    def test_yamanote_same_minute_continuation_and_osaki_terminator(self):
        joined = [r for r in self.runs if r.line == '630u2' and r.number == '706G/806G']
        osaki = WALK.index('大崎')
        self.assertTrue(any((osaki, 522, 522) in r.calls for r in joined))
        self.assertFalse(any(r.number.startswith('2364G/') for r in self.runs))
        for number, arrival in [('403G/503G', '05:32+1'), ('400G/500G', '05:34+1'), ('402G/502G', '05:51+1')]:
            t = minute(arrival)
            self.assertTrue(any((osaki, t, t + 1) in r.calls for r in self.runs if r.number == number), number)
