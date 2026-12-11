"""Match published stop-level arrival/departure pairs to the dated JR columns."""

import gzip
import json
import re
from collections import defaultdict
from datetime import date, datetime

from lxml import html
from functools import lru_cache
from unicodedata import normalize

from tokyo import ROOT

CACHE = ROOT / 'sources/timetables/new-year-2026'


def minute(value):
    if value is None:
        return None
    h, m = map(int, value.split(':'))
    return h % 24 * 60 + m


def station_name(name):
    return normalize('NFKC', name).replace('ヶ', 'ケ')


def working_numbers(number):
    # JR omits Metro's direction prefix and its Tozai rapid suffix (A841SR → 841S).
    metro = re.fullmatch(r'[AB](\d+[KSET])R?', number or '')
    return (number, metro[1]) if metro else (number,)


@lru_cache(None)
def holiday_stops():
    """Look up the other clock field by train, station and an observed JR clock field."""
    folder = CACHE / 'mini-tokyo'
    with gzip.open(folder / 'stations.json.gz', 'rt') as file:
        stations = {s['id']: station_name(s['title']['ja']) for s in json.load(file)}
    workings = {}
    for path in sorted(folder.glob('*-*.json.gz')):
        with gzip.open(path, 'rt') as file:
            for run in json.load(file):
                if 'SaturdayHoliday' in run['id'].split('.'):
                    workings[run['id']] = (run, 'mini-tokyo/' + path.name)
    lookup = defaultdict(dict)

    def add(number, station, arr, dep, source):
        if arr is not None:
            lookup[number, station, 'a', arr][dep] = source
        if dep is not None:
            lookup[number, station, 'd', dep][arr] = source

    for run, source in workings.values():
        stops = run['tt']
        numbers = set(working_numbers(run['n']))
        # A JR column can retain the JR number over a published through
        # working's adjoining operator or line. The minute must still match.
        for linked in (*run.get('pt', []), *run.get('nt', [])):
            if linked in workings:
                other, _ = workings[linked]
                if other['r'] != run['r']:
                    numbers.update(working_numbers(other['n']))
        for i, call in enumerate(stops):
            station = stations[call['s']]
            a, d = minute(call.get('a')), minute(call.get('d'))
            if a is not None and d is not None:
                for number in numbers:
                    add(number, station, a, d, source)
            elif i == 0 and not run.get('pt'):
                for number in numbers:
                    add(number, station, None, d, source)
            elif i == len(stops) - 1:
                if not run.get('nt'):
                    for number in numbers:
                        add(number, station, a, None, source)
                for rid in run.get('nt', []):
                    if rid not in workings:
                        continue
                    other, other_source = workings[rid]
                    first = other['tt'][0]
                    later = minute(first.get('d'))
                    if stations[first['s']] == station and a is not None and later is not None and (later - a) % 1440 < 90:
                        for n in (*working_numbers(run['n']), *working_numbers(other['n'])):
                            add(n, station, a, later, source + '+' + other_source)
    return lookup


def yahoo_train_files():
    folder = CACHE / 'yahoo-trains'
    return sorted([*folder.glob('[0-9]*.json.gz'), *folder.glob('night-2026.json.gz')])


@lru_cache(None)
def yahoo_stops():
    by_day = defaultdict(lambda: defaultdict(dict))
    for path in yahoo_train_files():
        with gzip.open(path, 'rt') as f:
            for record in json.load(f):
                if record.get('day_kind', '4') != '4' and path.name != 'night-2026.json.gz':
                    # A civil-date board can select a weekday template on Dec 31.
                    # For the night supplement we also matched the dated train
                    # number, station and civil departure. Other records can
                    # still pass the consecutive-stop check.
                    continue
                n = record['train']
                day = date.fromisoformat(record['service_date']).toordinal() if 'service_date' in record else None
                lookup = by_day[(day, record['table']) if 'table' in record else day]
                source = 'yahoo-trains/' + path.name + '#' + record['url'].split('?')[0].split('/')[-1]
                for station, arrival, departure in record['stops']:
                    s, a, d = station_name(station), minute(arrival), minute(departure)
                    for number in working_numbers(n):
                        if a is not None:
                            lookup[number, s, 'a', a][d] = source
                        if d is not None:
                            lookup[number, s, 'd', d][a] = source
    return by_day


@lru_cache(None)
def jr_train_stops():
    by_day = defaultdict(lambda: defaultdict(dict))
    for path in sorted((CACHE / 'trains').glob('*.html.gz')):
        with gzip.open(path) as file:
            doc = html.fromstring(file.read().decode())
        numbers = doc.xpath('//table[@id="tbl_train"]//tr[th="列車番号"]/td/text()')
        rows = doc.xpath('//table[@id="tbl_train"]//tr[@class="time"]')
        days = set()
        for table in doc.xpath('//table[@class="calendar-month"]'):
            y, m = map(int, re.findall(r'\d+', table.xpath('string(caption)')))
            for t in table.xpath('.//td[@class="ok"]'):
                day = date(y, m, int(t.text_content().strip()))
                if date(2026, 12, 30) <= day <= date(2027, 1, 1):
                    days.add(day.toordinal())
        for i, row in enumerate(rows):
            station = station_name(row.xpath('string(th)').strip())
            cells = row.xpath('td[@class="time"]')
            events = []
            for n, cell in zip(numbers, cells):
                clocks = {kind: minute(clock) for clock, kind in
                          re.findall(r'(\d\d:\d\d)\s*([着発])', cell.text_content())}
                if clocks:
                    events.append((n.strip(), clocks))
            pairs = []
            for n, clocks in events:
                if ('着' in clocks and '発' in clocks) or (i == 0 and '発' in clocks) or (
                        i == len(rows) - 1 and '着' in clocks):
                    pairs.append((n, clocks.get('着'), clocks.get('発')))
            if len(events) == 2 and '直通' in row.text_content():
                (left, a), (right, d) = events
                if '着' in a and '発' in d:
                    pairs.extend((n, a['着'], d['発']) for n in (left, right))
            source = 'trains/' + path.name
            for n, arr, dep in pairs:
                for day in days:
                    if arr is not None:
                        by_day[day][n, station, 'a', arr][dep] = source
                    if dep is not None:
                        by_day[day][n, station, 'd', dep][arr] = source
    return by_day


@lru_cache(None)
def dated_stop_checks():
    result = {}
    path = CACHE / 'dated-stop-checks.json.gz'
    if path.exists():
        with gzip.open(path, 'rt') as f:
            for url, rows in json.load(f).items():
                for day, table, number, station, departure, arrival in rows:
                    result[day, table, number, station, departure] = (datetime.fromisoformat(arrival), url)
    return result


def complete_call(number, name, arr, dep, first, last, verified, jr_source, through=(), day=None):
    """Resolve both clocks, including a terminal printed on a line-wide 発 row."""
    station = station_name(name)
    sa = jr_source if arr is not None else ''
    sd = jr_source if dep is not None else ''
    if arr is not None and dep is not None:
        return arr, dep, sa, sd
    field, clock = ('d', dep) if dep is not None else ('a', arr)
    other_field = 'a' if field == 'd' else 'd'
    table = jr_source.split('/')[-1][:5]
    indexes = (jr_train_stops().get(day, {}), yahoo_stops().get((day, table), {}),
               yahoo_stops().get(day, {}), yahoo_stops().get(None, {}), holiday_stops())
    candidates = (number, *sorted(set(through) - {number}))
    edge_status = ''
    # First respect the printed JR column heading. At the first or last
    # printed call, the same row can instead show the opposite event.
    for reverse_field in (False, True):
        if reverse_field and not ((last and field == 'd') or (first and field == 'a')):
            continue
        observed = other_field if reverse_field else field
        for n in candidates:
            for index in indexes:
                choices = index.get((n, station, observed, clock % 1440), {})
                if len(choices) != 1:
                    continue
                other, source = next(iter(choices.items()))
                if other is None:
                    if (first and observed == 'd') or (last and observed == 'a'):
                        edge_status = observed
                    continue
                if observed == 'a':
                    return clock, clock + (other - clock) % 1440, jr_source, source
                arrival, evidence = verified or (clock - (clock - other) % 1440, source)
                return arrival, clock, evidence, jr_source
    if edge_status == 'a':
        return clock, None, jr_source, 'terminus'
    if edge_status == 'd':
        return None, clock, 'origin', jr_source
    if verified:
        return verified[0], dep, verified[1], sd
    return arr, dep, sa, sd


@lru_cache(None)
def yahoo_sequences():
    """Index whole trains by a timed stop, including calls under an adjoining number."""
    index = defaultdict(list)
    dated = defaultdict(list)
    for path in yahoo_train_files():
        with gzip.open(path, 'rt') as f:
            for record in json.load(f):
                source = 'yahoo-trains/' + path.name + '#' + record['url'].split('?')[0].split('/')[-1]
                day = date.fromisoformat(record['service_date']).toordinal() if 'service_date' in record else None
                stops = [(station_name(s), minute(a), minute(d)) for s, a, d in record['stops']]
                for i, (s, a, d) in enumerate(stops):
                    for t in {a, d} - {None}:
                        record_key = (stops, i, source, day)
                        if 'table' not in record:
                            index[s, t].append(record_key)
                        if day is not None:
                            for number in working_numbers(record['train']):
                                dated[day, record.get('table'), number, s, t].append(record_key)
    return index, dated


def sequence_call(rows, k, jr_source, day, number, dated_only=False):
    """Match three consecutive JR calls, or two on the dated train with the same number."""
    if len(rows) < 2:
        return None
    def signature(index):
        s, a, d = rows[index]
        return station_name(s), (d if d is not None else a) % 1440

    def candidates(length, records):
        matches = {}
        for trip, i, source, valid_day in records:
            if valid_day is not None and valid_day != day:
                continue
            for first in range(max(0, k - length + 1), min(k, len(rows) - length) + 1):
                j = i - k + first
                if j < 0 or j + length > len(trip):
                    continue
                window = (signature(index) for index in range(first, first + length))
                if all(s == other and t in (a, d) for (s, t), (other, a, d) in zip(window, trip[j:j + length])):
                    matches[trip[i][1:]] = source + f' [{length} stops]'
        return matches

    index, dated = yahoo_sequences()
    at = signature(k)
    exact = dated.get((day, jr_source.split('/')[-1][:5], number, *at), ()) or dated.get((day, None, number, *at), ())
    matches = candidates(3, exact) or candidates(2, exact)
    if not matches and not dated_only:
        matches = candidates(3, index.get(at, ()))
    if len(matches) != 1:
        return None
    (a, d), source = next(iter(matches.items()))
    _, ja, jd = rows[k]
    clock = jd if jd is not None else ja
    if clock % 1440 == d:
        arr = clock - (clock - a) % 1440 if a is not None else None
        return arr, clock, source if arr is not None else 'origin', jr_source
    dep = clock + (d - clock) % 1440 if d is not None else None
    return clock, dep, jr_source, source if dep is not None else 'terminus'
