"""Export dated JR train columns with separate arrivals, departures and source references."""

import csv
import gzip
import io
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from new_year_trains import CACHE, read_table

FIELDS = ('service_date', 'table', 'column', 'train', 'stop', 'station',
          'arrival_jst', 'departure_jst', 'arrival_source', 'departure_source')


def export(path, output):
    with NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with temp.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding='utf-8') as f:
                writer = csv.writer(f, delimiter='\t', lineterminator='\n')
                writer.writerow(FIELDS)
                read_table(path, defaultdict(lambda: defaultdict(list)), writer)
        counts = Counter()
        previous_key = previous_time = None
        with gzip.open(temp, 'rt') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                key = r['service_date'], r['column']
                counts['rows'] += 1
                if r['arrival_jst'] and r['departure_jst']:
                    counts['both'] += 1
                for kind in ('arrival', 'departure'):
                    t = r[kind + '_jst']
                    if t:
                        if key == previous_key and t < previous_time:
                            raise ValueError(f'Nonchronological call in {path.stem}: {r}, after {previous_time}')
                        previous_key, previous_time = key, t
                    else:
                        counts[r[kind + '_source'] or 'unreported_' + kind] += 1
        temp.replace(output)
        return counts
    finally:
        temp.unlink(missing_ok=True)


def main():
    folder = CACHE / 'organized'
    folder.mkdir(exist_ok=True)
    tables = {}
    for path in sorted((CACHE / 'lines').glob('*.html.gz')):
        table = path.name[:5]
        tables[table] = export(path, folder / (table + '.tsv.gz'))
    fields = ['rows', 'both', 'origin', 'terminus', 'unreported_arrival', 'unreported_departure']
    with (folder / 'coverage.tsv').open('w') as file:
        writer = csv.writer(file, delimiter='\t', lineterminator='\n')
        writer.writerow(['table', *fields])
        tables['TOTAL'] = sum(tables.values(), Counter())
        for table, c in tables.items():
            writer.writerow([table, *(c[field] for field in fields)])


if __name__ == '__main__':
    main()
