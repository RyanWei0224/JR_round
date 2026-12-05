"""Passenger-facing destinations on the December JR East holiday station boards."""

import gzip
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

from lxml import html

from fetch_new_year import BASE, cached
from new_year_trains import CACHE


# A through train can appear under another service name on the platform.
PLATFORM_TABLES = {
    ('新宿', '223d2'): '658d2',
    ('横浜', '608u2'): '623d2',
    ('錦糸町', '213u2'): '222d2',
}


def document(path):
    return html.fromstring(gzip.decompress(path.read_bytes()).decode())


@lru_cache(None)
def station_indexes():
    return {
        a.text_content().split('(')[0]: urljoin(BASE, a.get('href'))
        for path in (CACHE / 'index').glob('pref-*.html.gz')
        for a in document(path).xpath('//a[contains(@href,"/list")]')
    }


@lru_cache(None)
def station_boards(station):
    url = station_indexes()[station]
    doc = document(cached('index/' + Path(url).name + '.gz', url))
    boards = defaultdict(set)
    for row in doc.xpath('//tr[./td[@class="holiday"]/a[contains(@href,"/timetable/")]]'):
        board, *tables = row.xpath('.//td[@class="holiday"]//a/@href')
        for table in tables:
            boards[Path(table).stem].add(urljoin(url, board))
    return boards


@lru_cache(None)
def departures(url):
    if '/2612/timetable/' not in url:
        raise ValueError(f'Expected a December 2026 station timetable: {url}')
    doc = document(cached('stations/' + Path(url).name + '.gz', url))
    labels = {}
    for text in doc.xpath('//dl[dt="行き先・経由"]/dd/span/text()'):
        codes, name = text.split('=', 1)
        labels.update(dict.fromkeys(codes.split('・'), name))
    title = doc.xpath('string(//h2[1])')
    loop = re.search(r'山手線\s+(\S+方面)\s+\(([内外]回り)\)', title)
    times = defaultdict(set)
    for row in doc.xpath('//tr[starts-with(@id,"time_")]'):
        hour = int(row.get('id')[5:]) % 24
        for cell in row.xpath('.//div[@data-dest]'):
            minute = int(cell.xpath('string(.//span[@class="minute"])'))
            parts = [labels[code] for code in cell.get('data-dest').split(',')]
            termini = [p for p in parts if not p.endswith('経由') and p != '環状運転']
            via = [p for p in parts if p.endswith('経由')]
            label = '・'.join(termini) + '行' if termini else ''
            if via:
                label += '（' + '・'.join(via) + '）'
            if loop:
                label = (f'{loop[2]}（{loop[1]}） ' + (label or '環状運転')).strip()
            href = cell.xpath('string(.//a[@href]/@href)')
            times[hour * 60 + minute].add((label, urljoin(url, href)))
    return times


@lru_cache(None)
def train_numbers(url):
    doc = document(cached('trains/' + Path(url).name + '.gz', url))
    return {td.text_content().strip() for td in doc.xpath('//tr[th="列車番号"]/td')}


def destination_label(table, number, station, departure):
    if number == 'BOUND':
        return '仮想列車'
    guides = station_boards(station)
    for candidate in (table, PLATFORM_TABLES.get((station, table))):
        options = {entry for url in guides.get(candidate, ())
                   for entry in departures(url).get(departure % 1440, ())}
        labels = {label for label, _ in options}
        if len(labels) > 1:
            numbers = set(number.split('/'))
            labels = {label for label, url in options if train_numbers(url) & numbers}
        if len(labels) == 1:
            return labels.pop()
        if labels:
            raise ValueError(f'Ambiguous JR destinations for {number} at {station}: {labels}')
    raise ValueError(f'No JR destination for {number} at {station}, minute {departure % 1440}, {table}')
