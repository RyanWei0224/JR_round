"""Supplement December JR columns from Yahoo holiday whole-train stop lists."""

import argparse
import csv
import gzip
import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import urlencode
from fetch_new_year import read_url

from lxml import etree, html

from new_year_calls import CACHE, station_name, working_numbers

BASE = 'https://transit.yahoo.co.jp'
FOLDER = CACHE / 'yahoo-trains'


def normalized(name):
    return station_name(name).split('(')[0]


def page_props(data):
    doc = html.fromstring(data)
    return json.loads(doc.xpath('string(//script[@id="__NEXT_DATA__"])'))['props']['pageProps']


def props(url):
    for attempt in range(3):
        try:
            return page_props(read_url(url, timeout=20))
        except (OSError, subprocess.CalledProcessError):
            if attempt == 2:
                raise


def store(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
    try:
        with open(name, 'wb') as f, gzip.GzipFile(fileobj=f, mode='wb', filename='', mtime=0) as compressed:
            compressed.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def read(path):
    with gzip.open(path, 'rt') as f:
        return json.load(f)


def cached(path, fetch):
    if not path.is_file():
        store(path, fetch())
    return read(path)


def search_codes(station, neighbor):
    params = dict(zip(('from','to','y','m','d','hh','m1','m2','type'),
                      (station,neighbor,'2026','12','31','12','0','0','1')))
    url = BASE + '/search/result?' + urlencode(params)
    features = props(url)['naviSearchParam']['featureInfoList']
    return {normalized(e['stationName']): e['stationCode'] for route in features for e in route['edgeInfoList']
            if e.get('stationName') and e.get('stationCode')}


def station_codes(needed=()):
    codes = {}
    for path in (CACHE / 'checks').glob('*.html.gz'):
        with gzip.open(path) as file:
            doc = html.fromstring(file.read())
        page = json.loads(doc.xpath('string(//script[@id="__NEXT_DATA__"])'))['props']['pageProps']
        for route in (page.get('naviSearchParam') or {}).get('featureInfoList', []):
            for edge in route['edgeInfoList']:
                if edge.get('stationName') and edge.get('stationCode'):
                    codes[normalized(edge['stationName'])] = edge['stationCode']
                for s in edge.get('stopStationList') or ():
                    codes[normalized(s['name'])] = s['code']
    for path in (FOLDER / 'boards').glob('*.json.gz'):
        if '-' not in path.name:
            result = read(path)
            if 'station' in result:
                codes[normalized(result['station'])] = path.name.split('.')[0]
    mapping = FOLDER / 'station-codes.json.gz'
    references = read(mapping) if mapping.exists() else {}
    for entries in references.values():
        codes.update(entries)
    missing = set(needed) - codes.keys()
    if missing:
        runs = {}
        for file in FOLDER.glob('*-*.json.gz'):
            if file == mapping:
                continue
            for record in read(file):
                names = {s for s, _, _ in record['stops']} & missing
                if names and record['url'] not in references:
                    runs[record['url']] = names
        while missing and runs:
            url = max(runs, key=lambda u: len(runs[u] & missing))
            if not (runs.pop(url) & missing):
                break
            detail = props(url)['timetableStationTrainResult']['timetable']
            entries = {normalized(c['stationName']): c['stationCode'] for c in detail['stopStation']}
            references[url] = entries
            codes.update(entries)
            missing.difference_update(entries)
            store(mapping, references)
    return codes


def groups(sid):
    url = BASE + '/timetable/' + sid
    data = props(url)
    detail = data['directionDetail']
    return {'url': url, 'station': detail['stationName'], 'groups': [(i['railName'], g['groupId']) for i in detail['directionItem']['routeInfos']
                                   for g in i['railGroup']]}


def board(sid, gid, day=None):
    date_query = '&ym=' + day[:7].replace('-', '') + '&d=' + str(int(day[8:])) if day else ''
    url = f'{BASE}/timetable/{sid}/{gid}?kind=4' + date_query
    page = props(url)
    data = page.get('timetableItem')
    if not data:
        return {'url': url, 'trains': []}
    if not day and data['driveDayKind'] != '4':
        raise ValueError(f'Expected holiday board at {url}')
    entries = []
    for h in data['hourTimeTable']:
        for row in h['minTimeTable']:
            num = row.get('vendorTrainId')
            href = f'{BASE}/timetable/{sid}/{gid}/{row["trainId"]}?kind=4&hh={h["hour"]}&mm={row["minute"]}'
            entries.append([num, f'{int(h["hour"])%24:02d}:{int(row["minute"]):02d}', href + date_query])
    return {'url': url, 'day_kind': data['driveDayKind'], 'trains': entries}


def full_train(entry, page):
    number, clock, url = entry
    t = page['timetableStationTrainResult']['timetable']
    def tm(v):
        if v is None:
            return None
        return f'{int(v)//100%24:02d}:{int(v)%100:02d}'
    return {'train': number, 'url': url, 'clock': clock, 'stops': [
        [normalized(s['stationName']), tm(s['arrivalTime']), tm(s['departureTime'])] for s in t['stopStation']
    ]}


def train_batch_pages(urls):
    """Use up to six HTTP streams and reuse connections to the timetable site."""
    if not urls:
        return []
    with TemporaryDirectory(dir=FOLDER) as tmp:
        config = os.environ.get('JR_TIMETABLE_CURL_CONFIG')
        cmd = ['curl', '-q', *(['--config', config] if config else []), '--compressed', '--http1.1', '--parallel', '--parallel-immediate',
               '--parallel-max', '6', '--silent', '--show-error', '--fail', '--location',
               '--max-time', '30', '--retry', '1']
        paths = []
        for i, url in enumerate(urls):
            path = Path(tmp) / str(i)
            paths.append(path)
            cmd.extend(['--output', str(path), '--url', url])
        subprocess.run(cmd, check=False)
        results = []
        for url, path in zip(urls, paths):
            try:
                page = page_props(path.read_bytes())
            except (OSError, ValueError, IndexError, etree.ParserError):
                page = props(url)
            results.append(page)
        return results


def targets(dated=False):
    wanted, stations, neighbors = set(), defaultdict(lambda: defaultdict(set)), {}
    for path in sorted((CACHE / 'organized').glob('*.gz')):
        previous = None
        with gzip.open(path, 'rt') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                key = (r['table'], r['train'], r['service_date'] if dated else None)
                s = normalized(r['station'])
                column = (r['service_date'], r['column'])
                prior = previous if previous and previous[0] == column else None
                if prior and prior[1] != s:
                    neighbors[s] = prior[1]
                    neighbors.setdefault(prior[1], s)
                if not r['arrival_source'] or not r['departure_source']:
                    wanted.add(key)
                    if r['departure_jst']:
                        stations[s][key].add(r['departure_jst'][-5:])
                    if prior and prior[2]:
                        stations[prior[1]][key].add(prior[2][-5:])
                previous = (column, s, r['departure_jst'])
    return wanted, stations, neighbors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-stations', type=int)
    parser.add_argument('--dated', action='store_true', help='look up each remaining service on its JR operating date')
    args = parser.parse_args()
    wanted, stations, neighbors = targets(args.dated)
    codes = station_codes(stations)
    remaining = wanted.copy()
    used = set()
    print('Train columns to supplement:', len(remaining), flush=True)
    while remaining and (args.max_stations is None or len(used) < args.max_stations):
        choices = {s: len(keys.keys() & remaining) for s, keys in stations.items() if s not in used}
        if not choices or max(choices.values()) == 0:
            break
        s = max(choices, key=lambda name: (choices[name] > 0 and name in codes, choices[name]))
        used.add(s)
        if s not in codes:
            codes.update(search_codes(s, neighbors[s]))
        if s not in codes:
            continue
        sid = codes[s]
        subset = stations[s].keys() & remaining
        gs = cached(FOLDER / 'boards' / (sid + '.json.gz'), lambda: groups(sid))['groups']
        selected = [g for name, g in gs if any(x in normalized(name) for x in
                    ('JR','東京メトロ千代田','東京メトロ東西','伊豆','富士急','東武日光','小田急','しなの鉄道','仙台空港','青い森','IGR','りんかい','東京臨海','東葉'))]
        matched = set()
        for day in sorted({key[2] for key in subset}):
            keys = defaultdict(set)
            for key in subset:
                if key[2] == day:
                    for t in stations[s][key]:
                        keys[key[1], t].add(key)
            for g in selected:
                suffix = '-' + day.replace('-', '') if day else ''
                name = f'{sid}-{g}{suffix}.json.gz'
                b = cached(FOLDER / 'boards' / name, lambda: board(sid, g, day))
                entries = [entry for entry in b['trains']
                           if any((n, entry[1]) in keys for n in working_numbers(entry[0]))]
                if not entries:
                    continue
                out = FOLDER / name
                records = {r['url']: r for r in read(out)} if out.exists() else {}
                new = [entry for entry in entries if entry[2] not in records]
                for i in range(0, len(new), 48):
                    batch = new[i:i + 48]
                    for entry, page in zip(batch, train_batch_pages([e[2] for e in batch])):
                        record = full_train(entry, page)
                        if day:
                            record['service_date'] = day
                            record['day_kind'] = b.get('day_kind', '4')
                        records[record['url']] = record
                    store(out, list(records.values()))
                for n, t, url in entries:
                    if any(name == s and d == t for name, a, d in records[url]['stops']):
                        for number in working_numbers(n):
                            matched.update(keys[number, t])
        remaining.difference_update(matched)
        print(s, 'matched', len(matched), 'remaining', len(remaining), flush=True)


if __name__ == '__main__':
    main()
