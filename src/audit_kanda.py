"""Count Tokyo services and Kanda stops in the cached December 2026 line tables."""
import csv
import gzip
import re
from html.parser import HTMLParser

from tokyo import ROOT


class LineTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.table = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table' and dict(attrs).get('class') == 'paper_table':
            self.table = {}
        if self.table is None:
            return
        if tag == 'tr':
            self.row = []
        if tag in ('th', 'td'):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.table is None:
            return
        if tag in ('th', 'td'):
            self.row.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr' and self.row:
            self.table[self.row[0]] = self.row[2:]
        if tag == 'table':
            self.tables.append(self.table)
            self.table = None


if __name__ == '__main__':
    root = ROOT / 'sources/timetables/kanda'
    total = skips = 0
    for entry in csv.DictReader((root/'urls.tsv').read_text().splitlines(), delimiter='\t'):
        name = entry['file']
        parser = LineTables()
        parser.feed(gzip.decompress((root/name).read_bytes()).decode('utf-8'))
        count = 0
        for table in parser.tables:
            # All Tokyo calls on the Chuo rapid table. On the other lines we
            # need a train that also serves Akihabara to make the known transfer.
            other = '東京' if name.startswith('658') else '秋葉原'
            columns = [table[k] for k in ('列車番号', '東京', other, '神田')]
            for train, tokyo, connection, kanda in zip(*columns, strict=True):
                if re.search(r'\d{4}', tokyo) and re.search(r'\d{4}', connection):
                    count += 1
                    if not re.search(r'\d{4}', kanda):
                        print('Kanda skip or missing stop time:', name, train, repr(kanda))
                        skips += 1
        if not count:
            raise ValueError(f'No relevant train columns in {name}')
        print(name, count)
        total += count
    print(f'{total} relevant train columns across weekday/holiday tables, {skips} without a Kanda stop.')
