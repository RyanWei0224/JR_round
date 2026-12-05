"""Locate JR's dated whole-train pages for gaps at the ends of its printed columns."""
import csv
import gzip
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from new_year_destinations import PLATFORM_TABLES, departures, station_boards, train_numbers
from new_year_trains import CACHE


def main():
    requests = defaultdict(list)
    for path in sorted((CACHE / 'organized').glob('*.gz')):
        with gzip.open(path, 'rt') as f:
            groups = defaultdict(list)
            for row in csv.DictReader(f, delimiter='\t'):
                groups[row['service_date'], row['column']].append(row)
            for rows in groups.values():
                if any(not r[k] for r in (rows[0], rows[-1]) for k in ('departure_source', 'arrival_source')):
                    r = rows[0]
                    for station in rows[:-1]:
                        if station['departure_jst']:
                            requests[r['table'], r['train']].append((station['station'], station['departure_jst'][-5:]))

    def find(item):
        (table, number), candidates = item
        seen = set()
        for station, clock in dict.fromkeys(candidates):
            if station not in indexes:
                continue
            guides = station_boards(station)
            for tag in (table, PLATFORM_TABLES.get((station, table))):
                for url in guides.get(tag, ()):
                    h, m = map(int, clock.split(':'))
                    for _, train_url in departures(url).get(60*h + m, ()):
                        if train_url in seen:
                            continue
                        seen.add(train_url)
                        if number in train_numbers(train_url):
                            return train_url
        return None

    from new_year_destinations import station_indexes
    from fetch_new_year import update_boarding_sources
    indexes = station_indexes()
    with ThreadPoolExecutor(4) as pool:
        urls = {u for u in pool.map(find,requests.items()) if u}
    update_boarding_sources(urls)
    print('JR train pages matched:', len(urls), 'for', len(requests), 'columns')


if __name__ == '__main__':
    main()
