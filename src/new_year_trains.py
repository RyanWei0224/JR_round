"""Read dated JR holiday train columns and project them onto the verified route."""

import csv
import gzip
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import lru_cache
from unicodedata import normalize

from lxml import html

from new_year_calls import CACHE, complete_call, dated_stop_checks, sequence_call
from tokyo import ROOT

WALK = [
    re.sub(r'^（[^）]+）', '', s)
    for s in json.loads((ROOT / 'results/tokyo-registered.json').read_text())['operating']
]
SPANS = {}
SERVICE_NAMES = {}
for row in (ROOT / 'data/tokyo-1048-timetable-spans.tsv').read_text().splitlines():
    if row and not row.startswith('#'):
        line, intervals, service = row.split('\t')
        SPANS[line] = [tuple(map(int, s.split('-'))) for s in intervals.split()]
        SERVICE_NAMES[line] = service

BASE_DATE = date(2026, 12, 31).toordinal()
FREE = re.compile(r'^(普通|快速|中央特快|青梅特快|特別快速)( |$)')

# JR East's winter notice, p. 8. The Yamanote table lists 大崎 at both ends.
NIGHT_SECTIONS = (
    ('630u2', '大崎', '大崎'),
    ('623u2', '桜木町', '大宮'),
    ('659u2', '三鷹', '千葉'),
    ('658u2', '高尾', '三鷹'),
    ('222u2', '逗子', '横浜'),
    ('213d2', '千葉', '成田'),
)

# Approach station timetables distinguish circular workings and 大崎 terminators.
YAMANOTE_APPROACH = {'630u2': ('渋谷', '0808061'), '630d2': ('品川', '0788051')}


@lru_cache(None)
def overnight_stations():
    stations = set()
    for line, start, end in NIGHT_SECTIONS:
        path = CACHE / 'lines' / f'{line}.html.gz'
        dom = html.fromstring(gzip.decompress(path.read_bytes()).decode())
        calls = [
            normalize('NFKC', row[0].text_content().strip())
            for row in dom.xpath('//table[@class="paper_table"]/tr')
            if row[1].text_content().strip() in ('着', '発')
        ]
        first = calls.index(start)
        last = calls.index(end, first + 1)
        stations.update(calls[first : last + 1])
    stations.remove('東千葉')  # The announcement explicitly says the trains pass it.
    return frozenset(stations)


@lru_cache(None)
def dates_in(text):
    """Expand JR's month/day lists including lists containing cross-month ranges."""
    result = set()
    for clause in text.split('と'):
        tokens = list(re.finditer(r'(?:(\d+)月)?(\d+)(?:日)?', clause))
        previous = None
        month = None
        for i, token in enumerate(tokens):
            if token[1]:
                month = int(token[1])
            if month is None:
                raise ValueError(text)
            day = date(2026 if month >= 11 else 2027, month, int(token[2])).toordinal()
            if i and '～' in clause[tokens[i - 1].end() : token.start()]:
                result.update(range(previous, day + 1))
            elif clause[token.end() :].startswith('まで'):
                result.update(range(date(2026, 11, 1).toordinal(), day + 1))
            else:
                result.add(day)
            previous = day
    return result


def operates(note, day):
    if note in ('全日', '土休日'):
        return True
    if note == '平日':
        return False
    if note.startswith(('時変', '◆', '臨停')):
        return (day in dates_in(note)) != ('運休' in note)
    raise ValueError(f'Unrecognized service calendar {note!r}')


@dataclass(frozen=True)
class Run:
    line: str
    number: str
    # Ordered (index on the forward route, arrival, departure) in civil minutes.
    calls: tuple
    service: str = field(default='', compare=False)


@lru_cache(None)
def dated_arrivals():
    """Verified arrival minutes for rows where JR prints only departure."""
    def clock(value):
        hour, minute = map(int, value.split(':'))
        return hour * 60 + minute

    result = {}
    with (CACHE / 'station-arrivals.tsv').open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            day = date.fromisoformat(row['date']).toordinal() - BASE_DATE
            dep = day * 1440 + clock(row['jr_departure'])
            # Date is the civil departure date, including dwells across midnight.
            dwell = (clock(row['jr_departure']) - clock(row['arrival'])) % 1440
            result[row['table'], row['train'], row['station'], dep] = (dep - dwell, row['source'])
    return result


def project(line, number, calls, service=''):
    """Only consecutive actual calls on one authorized route span form a ride."""
    for low, high in SPANS[line[:3]]:
        idx = {WALK[k]: k for k in range(low, high + 1)}
        section = []
        for name, arr, dep in calls:
            pos = idx.get(name)
            if section and (
                pos is None
                or pos == section[-1][0]
                or len(section) > 1
                and (pos - section[-1][0]) * (section[-1][0] - section[-2][0]) < 0
            ):
                if len(section) >= 2:
                    yield Run(line, number, tuple(section), service)
                section = []
            if pos is not None:
                section.append((pos, arr, dep))
        if len(section) >= 2:
            yield Run(line, number, tuple(section), service)


def civil_clock(t):
    if t is None:
        return ''
    day, minutes = divmod(t, 1440)
    return f'{date.fromordinal(BASE_DATE + day)} {minutes // 60:02d}:{minutes % 60:02d}'


def read_table(path, joins, writer=None, published=None):
    line = path.name[:5]
    arrivals = dated_arrivals()
    dom = html.fromstring(gzip.decompress(path.read_bytes()).decode())
    rows = dom.xpath('//table[@class="paper_table"]/tr')
    labels = [r[0].text_content().strip() for r in rows]
    flags = [r[1].text_content().strip() for r in rows]
    cells = [r.xpath('td') for r in rows]

    def columns(label):
        return [c.text_content().strip() for c in cells[labels.index(label)]]

    nums = columns('列車番号')
    names = columns('列車名')
    notes = columns('運転日')
    variants = defaultdict(list)
    for i, number in enumerate(nums):
        if FREE.match(names[i]) and '後閑駅開業' not in names[i]:
            variants[number].append(i)
    if not (len(nums) == len(names) == len(notes)):
        raise ValueError(f'Inconsistent train columns in {path}')
    station_rows = [
        (normalize('NFKC', labels[k]), flag, cells[k]) for k, flag in enumerate(flags) if flag in ('発', '着')
    ]
    # A corner links adjacent timetable columns when a through train changes
    # number. This includes same-minute continuations at 高麗川.
    numbered_through = set()
    for station, flag, row in station_rows:
        for col, cell in enumerate(row):
            if flag == '着' and col and cell.text == '┐':
                numbered_through.add((col - 1, col, station))
            elif flag == '発' and col + 1 < len(row) and cell.text == '┘':
                numbered_through.add((col, col + 1, station))

    linked_columns = defaultdict(set)
    for left, right, _ in numbered_through:
        linked_columns[left].add(right)
        linked_columns[right].add(left)

    def through_link(label, column):
        if label not in labels:
            return ''
        href = cells[labels.index(label)][column].xpath('a/@href')
        return href[0].split('/')[-1][:5] if href else ''

    runs = set()
    for offset in (-1, 0, 1):
        day = BASE_DATE + offset
        by_column = defaultdict(list)
        for number, variants_for_train in variants.items():
            active = [i for i in variants_for_train if operates(notes[i], day)]
            changed = [i for i in active if notes[i].startswith(('時変', '臨停'))]
            for i in changed or active:
                calls = []
                clock = None
                shift = offset * 1440
                for station, flag, values in station_rows:
                    cell = values[i]
                    value = cell.findtext('button') if cell.find('button') is not None else cell.text
                    if not value or not re.fullmatch(r'\d{4}', value.strip()):
                        continue
                    text = value.strip()
                    minutes = int(text[:2]) * 60 + int(text[2:])
                    # The special Dec 31 service day includes 27:xx trains.
                    after_midnight = minutes < 180 or ('12月31日運転' in notes[i] and minutes < 240)
                    if clock is None and after_midnight and '1月1日運転' not in notes[i]:
                        shift += 1440  # after midnight on the preceding operating day
                    if clock is not None and minutes < clock:
                        shift += 1440
                    clock = minutes
                    when = minutes + shift
                    if calls and calls[-1][0] == station and flag == '発':
                        calls[-1][2] = when
                    else:
                        calls.append([station, when if flag == '着' else None, when if flag == '発' else None])
                if not calls:
                    continue
                last_time = max(t for t in calls[-1][1:] if t is not None)
                first_time = min(t for t in calls[0][1:] if t is not None)
                if last_time >= 0 and first_time < 2880:
                    through = {nums[j] for j in linked_columns[i] if operates(notes[j], day)}
                    jr_calls = tuple(calls)
                    for k, (station, a, d) in enumerate(jr_calls):
                        jr_source = 'lines/' + path.name
                        verified = arrivals.get((line, number, station, d))
                        dated_pair = None
                        if (a is None or d is None) and not verified:
                            dated_pair = sequence_call(jr_calls, k, jr_source, day, number, dated_only=True)
                        arr, dep, sa, sd = dated_pair or complete_call(
                            number, station, a, d, k == 0, k == len(calls) - 1, verified, jr_source, through, day)
                        if not sa or not sd:
                            matched = sequence_call(jr_calls, k, 'lines/' + path.name, day, number)
                            if matched is not None:
                                arr, dep, sa, sd = matched
                        if not sa:
                            key = (date.fromordinal(day).isoformat(), line, number, station, civil_clock(dep))
                            evidence = dated_stop_checks().get(key)
                            if evidence:
                                stamp, sa = evidence
                                arr = (stamp.date().toordinal() - BASE_DATE) * 1440 + stamp.hour * 60 + stamp.minute
                        if published is not None and arr is not None:
                            published.add((line, number, station, arr))
                        if writer is not None:
                            writer.writerow((date.fromordinal(day), line, i, number, k, station,
                                             civil_clock(arr), civil_clock(dep), sa, sd))
                        calls[k] = [station, arr if arr is not None else dep, dep if dep is not None else arr]
                    for run in project(line, number, calls, names[i]):
                        runs.add(run)
                        by_column[i].append(run)
                        for before, at in ((True, run.calls[0]), (False, run.calls[-1])):
                            # Only these junctions join different paper tables on
                            # this walk without an intervening change of direction.
                            if at[0] not in (86, 140, 169, 301, 337):
                                continue
                            other = through_link('前の区間' if before else '次の区間', i)
                            remote_label = '始発' if before else '終着'
                            remote = (
                                cells[labels.index(remote_label)][i].text_content().split()
                                if remote_label in labels
                                else []
                            )
                            endpoint = None
                            if len(remote) == 2 and remote[1].isdigit():
                                endpoint = (remote[0], int(remote[1][:2]) * 60 + int(remote[1][2:]))
                            times = {(st, t % 1440) for st, a, d in calls for t in (a, d)}
                            joins[at[0], offset][before].append((run, other, endpoint, times))
        for left_col, right_col, station in sorted(numbered_through):
            for left in by_column[left_col]:
                pos, arrival, _ = left.calls[-1]
                if WALK[pos] != station:
                    continue
                for right in tuple(by_column[right_col]):
                    start, _, dep = right.calls[0]
                    if (
                        start != pos
                        or dep < arrival
                        or (pos - left.calls[0][0]) * (right.calls[-1][0] - pos) <= 0
                    ):
                        continue
                    joined = Run(
                        line,
                        left.number + '/' + right.number,
                        left.calls[:-1] + ((pos, arrival, dep),) + right.calls[1:],
                        left.service if left.service == right.service else '',
                    )
                    if joined not in runs:
                        runs.add(joined)
                        by_column[right_col].append(joined)
    return runs


def osaki_continuations(runs):
    """Follow trains across the two ends of JR's 大崎-to-大崎 paper grid."""
    osaki = WALK.index('大崎')
    outbound = defaultdict(list)
    for run in runs:
        if run.line in YAMANOTE_APPROACH and run.calls[0][0] == osaki:
            outbound[run.line, run.calls[0][2]].append(run)

    links = defaultdict(set)
    with gzip.open(CACHE / 'osaki-continuations.json.gz', 'rt') as f:
        for rows in json.load(f).values():
            for line, day, first, clock, second, dwell in rows:
                arrival = (date.fromisoformat(day).toordinal() - BASE_DATE) * 1440 + clock
                links[line, first, arrival].add((second, arrival + dwell))

    # Some changed workings have a single-number JR page. A dated whole-train
    # stop list can still show passengers staying on board through Osaki.
    with gzip.open(CACHE / 'yahoo-trains/night-2026.json.gz', 'rt') as f:
        for record in json.load(f):
            line = record['table']
            if line not in YAMANOTE_APPROACH:
                continue
            anchor = datetime.fromisoformat(record['boarding_jst'])
            base = (anchor.date().toordinal() - BASE_DATE) * 1440 + anchor.hour * 60 + anchor.minute
            stops = record['stops']
            for i, (station, a, d) in enumerate(stops[1:-1], 1):
                if station != '大崎' or not (a and d):
                    continue
                am, dm = (int(t[:2]) * 60 + int(t[-2:]) for t in (a, d))
                # A Yamanote lap takes about an hour. Select the occurrence of
                # the reported clock nearest the civil-dated boarding event.
                arrival = base + (am - base + 720) % 1440 - 720
                departure = arrival + (dm - am) % 1440
                onward = stops[i + 1]
                choices = [r for r in outbound[line, departure]
                           if WALK[r.calls[1][0]] == onward[0] and civil_clock(r.calls[1][2])[-5:] == onward[2]]
                if len(choices) == 1:
                    links[line, record['train'], arrival].add((choices[0].number, departure))

    for left in runs:
        if left.line not in YAMANOTE_APPROACH or left.calls[-1][0] != osaki:
            continue
        arrival = left.calls[-1][1]
        for number, dep in links[left.line, left.number, arrival]:
            for right in outbound[left.line, dep]:
                if right.number == number:
                    yield Run(left.line, left.number + '/' + right.number,
                              left.calls[:-1] + ((osaki, arrival, dep),) + right.calls[1:],
                              left.service if left.service == right.service else '')


def load_runs(published=None):
    runs = set()
    joins = defaultdict(lambda: defaultdict(list))
    for line in sorted(SPANS):
        for direction in 'du':
            runs.update(read_table(CACHE / 'lines' / f'{line}{direction}2.html.gz', joins, published=published))
    for sides in joins.values():
        for left, following, destination, left_calls in sides[False]:
            for right, previous, origin, right_calls in sides[True]:
                # Some tables print the other half locally and only one side
                # links out. Match its published remote station AND minute.
                if not (
                    (following == right.line and destination in right_calls)
                    or (previous == left.line and origin in left_calls)
                ):
                    continue
                p, a, _ = left.calls[-1]
                _, _, d = right.calls[0]
                if 0 <= d - a <= 60 and (p - left.calls[0][0]) * (right.calls[-1][0] - p) > 0:
                    runs.add(
                        Run(
                            left.line + '+' + right.line,
                            left.number + '/' + right.number,
                            left.calls[:-1] + ((p, a, d),) + right.calls[1:],
                            left.service if left.service == right.service else '',
                        )
                    )
    runs |= set(osaki_continuations(runs))
    # Prefer the number actually ridden when a leg lies entirely on one side
    # of a through train's number change and both representations tie.
    return sorted(runs, key=lambda r: ('/' in r.number, r.line, r.number, r.calls))
