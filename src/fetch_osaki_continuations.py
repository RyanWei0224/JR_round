"""Extract dated same-train continuations at 大崎 from JR's linked Yamanote train pages."""
import gzip
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urljoin

from lxml import html

from fetch_new_year import BASE, read_url
from fetch_new_year_stops import store
from new_year_trains import CACHE, YAMANOTE_APPROACH


def operating_dates(doc):
    for table in doc.xpath('//table[@class="calendar-month"]'):
        year, month = map(int, re.findall(r'\d+', table.xpath('string(caption)')))
        for cell in table.xpath('.//td[@class="ok"]'):
            day = date(year, month, int(cell.text_content().strip()))
            if date(2026, 12, 30) <= day <= date(2027, 1, 1):
                yield day


def read_links(item):
    line, url = item
    doc = html.fromstring(read_url(url).decode())
    days = list(operating_dates(doc))
    numbers = [n.strip() for n in doc.xpath('//table[@id="tbl_train"]//tr[th="列車番号"]/td/text()')]
    rows = []
    for stop in doc.xpath('//table[@id="tbl_train"]//tr[@class="time" and th[normalize-space()="大崎"]]'):
        cells = stop.xpath('td[@class="time"]')
        for i, (first, second) in enumerate(zip(cells, cells[1:])):
            if not first.xpath('.//span[@class="arrow_loop_next" or @class="arrow_next"]'):
                continue
            arr = re.search(r'(\d+):(\d+)\s*着', first.text_content())
            dep = re.search(r'(\d+):(\d+)\s*発', second.text_content())
            if arr is None or dep is None:
                continue
            a = int(arr[1]) * 60 + int(arr[2])
            d = int(dep[1]) * 60 + int(dep[2])
            for day in days:
                civil = day + timedelta(days=a // 1440)
                rows.append([line, civil.isoformat(), numbers[i], a % 1440, numbers[i + 1], (d - a) % 1440])
    return url, rows


def main():
    entries = []
    for line, (_, page) in YAMANOTE_APPROACH.items():
        file = f'{page}.html'
        board_url = urljoin(BASE, f'2612/timetable/tt{page[:4]}/{file}')
        board = html.fromstring(gzip.decompress((CACHE / 'stations' / (file + '.gz')).read_bytes()).decode())
        links = set(board.xpath('//div[@data-dest]//a/@href'))
        entries.extend((line, urljoin(board_url, h)) for h in sorted(links))
    with ThreadPoolExecutor(6) as pool:
        data = {url: rows for url, rows in pool.map(read_links, entries) if rows}
    store(CACHE / 'osaki-continuations.json.gz', data)
    print(f'{sum(map(len, data.values()))} through connections from {len(data)} dated JR train pages.')


if __name__ == '__main__':
    main()
