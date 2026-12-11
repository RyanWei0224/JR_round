"""Verify remaining arrival minutes with dated, direct trips from the preceding timed stop."""

import csv
import gzip
from collections import defaultdict
from datetime import datetime, timedelta
from urllib.parse import urlencode

from fetch_new_year_stops import BASE, normalized, read, store, train_batch_pages
from new_year_calls import CACHE


def main():
    observed = CACHE / 'dated-stop-checks.json.gz'
    checks = read(observed) if observed.exists() else {}
    requests = defaultdict(list)
    edges = defaultdict(set)
    for path in sorted((CACHE / 'organized').glob('*.gz')):
        prev = None
        with gzip.open(path, 'rt') as f:
            for row in csv.DictReader(f, delimiter='\t'):
                if prev and all(prev[k] == row[k] for k in ('service_date', 'column')) and prev['departure_jst']:
                    s, e, dt = prev['station'], row['station'], prev['departure_jst']
                    key = s, e, dt
                    edges[key].add(row['train'])
                    if not row['arrival_source']:
                        requests[key].append(row)
                prev = row
    todo = {}
    for (s, e, dt), rows in requests.items():
        if len(edges[s, e, dt]) != 1:
            continue
        t = datetime.fromisoformat(dt)
        mm = f'{t.minute:02}'
        params = dict(zip(('from','to','y','m','d','hh','m1','m2','type'),
                          (s,e,t.year,f'{t.month:02}',f'{t.day:02}',f'{t.hour:02}',mm[0],mm[1],'1')))
        url = BASE + '/search/result?' + urlencode(params)
        if url not in checks:
            todo[url] = (s,e,dt,rows)
    print('Unambiguous dated queries:', len(todo), flush=True)
    urls = sorted(todo)
    for i in range(0, len(urls), 48):
        chunk = urls[i:i + 48]
        for url, props in zip(chunk, train_batch_pages(chunk)):
            s, e, dt, rows = todo[url]
            arrivals = set()
            for f in (props.get('naviSearchParam') or {}).get('featureInfoList', []):
                info = f['summaryInfo']
                if str(info['transferCount']) != '0' or info['departureTime'] != dt[-5:]:
                    continue
                points = f['edgeInfoList']
                if (len(points) != 2 or normalized(points[0].get('stationName', '')) != normalized(s)
                        or normalized(points[-1].get('stationName', '')) != normalized(e)
                        or points[0].get('stopStationList')):
                    continue
                arrivals.add(info['arrivalTime'])
            data = []
            if len(arrivals) == 1:
                arrival = arrivals.pop()
                from_time = datetime.fromisoformat(dt)
                for r in rows:
                    to_time = datetime.fromisoformat(r['departure_jst'])
                    a = to_time.replace(hour=int(arrival[:2]), minute=int(arrival[3:]))
                    if a > to_time:
                        a -= timedelta(days=1)
                    if from_time <= a <= to_time:
                        data.append([r['service_date'], r['table'], r['train'], r['station'],
                                     r['departure_jst'], a.isoformat(' ', timespec='minutes')])
            checks[url] = data
        store(observed, checks)
    print('Confirmed dated fields:', sum(len(x) for x in checks.values()), flush=True)


if __name__ == '__main__':
    main()
