"""Cache dated Yahoo stop lists for special and retimed trains on JR's six New Year sections."""
import csv
import gzip
from collections import defaultdict
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

from lxml import html

from fetch_new_year_stops import (
    FOLDER, board, full_train, groups, normalized, read, station_codes, store, train_batch_pages,
)
from new_year_trains import CACHE, NIGHT_SECTIONS, operates

# Yahoo groups by passenger service. The 千葉–成田 and 横浜–逗子 trains can
# appear under either line name on the station board.
SERVICES = {
    '630': ('山手線',), '623': ('京浜東北', '根岸線'), '659': ('中央・総武', '総武線'),
    '658': ('中央線',), '222': ('横須賀',), '213': ('成田線', '総武本線'),
}
DATES = ('2026-12-31', '2027-01-01')


def targets():
    sites = defaultdict(lambda: defaultdict(set))
    for sample, _, _ in NIGHT_SECTIONS:
        family = sample[:3]
        for direction in 'du':
            table = family + direction + '2'
            path = CACHE / 'lines' / (table + '.html.gz')
            doc = html.fromstring(gzip.decompress(path.read_bytes()).decode())
            notes = doc.xpath('//tr[th[1][normalize-space()="運転日"]]/td')
            with gzip.open(CACHE / 'organized' / (table + '.tsv.gz'), 'rt') as f:
                for row in csv.DictReader(f, delimiter='\t'):
                    service_day = row['service_date']
                    when = row['departure_jst']
                    if not ('2026-12-31 21:00' <= when < '2027-01-01 06:30' and service_day in DATES):
                        continue
                    note = notes[int(row['column'])].text_content().strip()
                    if not note.startswith(('◆', '時変')) or not operates(note, date.fromisoformat(service_day).toordinal()):
                        continue
                    key = service_day, table, row['train']
                    sites[normalized(row['station']), family][key].add(when)
    return sites


def departure_stamp(url):
    query = parse_qs(urlsplit(url).query)
    day = datetime.strptime(query['ym'][0], '%Y%m').replace(day=int(query['d'][0]))
    return (day + timedelta(hours=int(query['hh'][0]), minutes=int(query['mm'][0]))).isoformat(' ', timespec='minutes')


def main():
    sites = targets()
    codes = station_codes()
    output = FOLDER / 'night-2026.json.gz'
    station_ids = {code: name for name, code in codes.items()}
    records = []
    for r in read(output) if output.exists() else ():
        station = station_ids.get(urlsplit(r['url']).path.split('/')[2])
        key = r['service_date'], r['table'], r['train']
        expected = sites.get((station, r['table'][:3]), {}).get(key, ())
        if r['boarding_jst'] in expected and r['boarding_jst'] == departure_stamp(r['url']):
            records.append(r)
    confirmed = {(r['service_date'], r['table'], r['train']) for r in records}
    needed = set().union(*(s.keys() for s in sites.values()))
    todo = {site for site in sites if site[0] in codes}
    while todo and needed - confirmed:
        station, family = max(sorted(todo), key=lambda site: len(sites[site].keys() - confirmed))
        todo.remove((station, family))
        requested = sites[station, family]
        if not requested.keys() - confirmed:
            break
        sid = codes[station]
        cached_groups = FOLDER / 'boards' / (sid + '.json.gz')
        labels = (read(cached_groups) if cached_groups.exists() else groups(sid))['groups']
        for label, gid in labels:
            if not any(word in normalized(label) for word in SERVICES[family]):
                continue
            # The provider files the small hours under the preceding service day.
            for board_day in DATES:
                current = board(sid, gid, board_day)
                batch = {}
                for entry in current['trains']:
                    number, _, url = entry
                    for key, times in requested.items():
                        if key not in confirmed and key[2] == number and departure_stamp(url) in times:
                            batch[key] = entry
                pages = train_batch_pages([e[2] for e in batch.values()])
                for (key, entry), page in zip(batch.items(), pages, strict=True):
                    record = full_train(entry, page)
                    if not any(s == station and d == entry[1] for s, _, d in record['stops']):
                        continue
                    record.update(service_date=key[0], table=key[1], boarding_jst=departure_stamp(entry[2]),
                                  day_kind=current['day_kind'])
                    records.append(record)
                    confirmed.add(key)
                if not requested.keys() - confirmed:
                    break
        print(station, family, len(confirmed & needed), '/', len(needed), flush=True)
    if missing := needed - confirmed:
        raise ValueError(f'Missing dated stop lists: {sorted(missing)}')
    store(output, sorted(records, key=lambda r: (r['service_date'], r['table'], r['train'], r['url'])))
    print(f'All {len(needed)} dated train columns matched.')


if __name__ == '__main__':
    main()
