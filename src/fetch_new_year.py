"""Cache JR's two holiday timetable directions for every line on the 1048.1 km route."""

import argparse
import csv
import gzip
import io
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from lxml import html

from new_year_trains import CACHE, SPANS, YAMANOTE_APPROACH

BASE = 'https://timetables.jreast.co.jp/'
STATIONS = [
    "馬橋",
    "松戸",
    "北千住",
    "三河島",
    "日暮里",
    "西日暮里",
    "田端",
    "東京",
    "新宿",
    "西国分寺",
    "武蔵浦和",
    "赤羽",
    "南浦和",
    "西船橋",
    "千葉",
    "佐倉",
    "成田",
    "佐原",
    "松岸",
    "成東",
    "大網",
    "上総一ノ宮",
    "安房鴨川",
    "館山",
    "木更津",
    "蘇我",
    "錦糸町",
    "秋葉原",
    "神田",
    "御茶ノ水",
    "四ツ谷",
    "代々木",
    "渋谷",
    "大崎",
    "品川",
    "川崎",
    "武蔵小杉",
    "横浜",
    "大船",
    "茅ケ崎",
    "橋本",
    "八王子",
    "立川",
    "拝島",
    "高麗川",
    "川越",
    "大宮",
    "高崎",
    "新前橋",
    "小山",
    "友部",
    "土浦",
    "取手",
    "我孫子",
    "柏",
    "北小金",
]


def read_url(url, timeout=35):
    config = os.environ.get('JR_TIMETABLE_CURL_CONFIG')
    if config:
        return subprocess.check_output(['curl', '-q', '--config', config, '--compressed', '--fail', '--silent',
                                        '--show-error', '--location', '--max-time', str(timeout), url])
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def cached(name, url, refresh=False):
    path = CACHE / name
    if path.exists() and not refresh:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            data = read_url(url)
            break
        except (OSError, subprocess.CalledProcessError):
            if attempt == 2:
                raise
    if name.endswith('.gz'):
        data = gzip.compress(data, mtime=0)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
    os.replace(temp.name, path)
    return path


def update_boarding_sources(train_urls=()):
    path = CACHE / 'boarding-sources.tsv'
    with path.open() as f:
        entries = {r['file']: r['url'] for r in csv.DictReader(f, delimiter='\t')}
    for station in (CACHE / 'stations').glob('*.html.gz'):
        name = station.stem
        entries['stations/' + station.name] = BASE + f'2612/timetable/tt{name[:4]}/{name}'
    for index in (CACHE / 'index').glob('list*.html.gz'):
        entries['index/' + index.name] = BASE + 'timetable/' + index.stem
    for url in train_urls:
        entries['trains/' + url.rsplit('/', 1)[-1] + '.gz'] = url
    missing = {p.name[:-3] for p in (CACHE / 'trains').glob('*.html.gz') if 'trains/' + p.name not in entries}
    if missing:
        for board in (CACHE / 'stations').glob('*.html.gz'):
            doc = html.fromstring(gzip.decompress(board.read_bytes()))
            for href in doc.xpath('//a[contains(@href,"/train/")]/@href'):
                name = href.rsplit('/', 1)[-1]
                if name in missing:
                    entries['trains/' + name + '.gz'] = urljoin(entries['stations/' + board.name], href)
                    missing.remove(name)
            if not missing:
                break
    content = io.StringIO()
    writer = csv.writer(content, delimiter='\t', lineterminator='\n')
    writer.writerow(('file', 'url'))
    writer.writerows(sorted(entries.items()))
    data = content.getvalue().encode()
    if data != path.read_bytes():
        with NamedTemporaryFile(dir=path.parent, delete=False) as f:
            f.write(data)
        os.replace(f.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true', help='replace cached sources with fresh copies')
    parser.add_argument('--supplements', action='store_true',
                        help='also restore archived boarding guides, comparison data and dated checks')
    args = parser.parse_args()
    refresh = args.refresh
    manifest = {'index.html.gz': BASE, 'winter.pdf': 'https://www.jreast.co.jp/press/2026/20261022_ho.pdf'}
    for _, page in YAMANOTE_APPROACH.values():
        manifest[f'stations/{page}.html.gz'] = BASE + f'2612/timetable/tt{page[:4]}/{page}.html'
    for name, url in manifest.items():
        cached(name, url, refresh)
    stations = {}
    for prefecture in (8, 9, 10, 11, 12, 13, 14):
        name = f'index/pref-{prefecture}.html.gz'
        url = BASE + f'cgi-bin/st_search.cgi?token={prefecture}'
        manifest[name] = url
        dom = html.fromstring(gzip.decompress(cached(name, url, refresh).read_bytes()).decode())
        for a in dom.xpath('//a[contains(@href,"/list")]'):
            stations[a.text_content().split('(')[0]] = urljoin(BASE, a.get('href'))
    for station in STATIONS:
        url = stations[station]
        manifest['index/' + url.split('/')[-1] + '.gz'] = url
    for line in SPANS:
        for direction in 'du':
            name = f'{line}{direction}2.html'
            manifest['lines/' + name + '.gz'] = BASE + '2612/timetable-v/' + name
    with ThreadPoolExecutor(5) as pool:
        entries = [(n, u) for n, u in manifest.items() if n.startswith(('index/list', 'lines/'))]
        list(pool.map(lambda item: cached(*item, refresh=refresh), entries))
    with (CACHE / 'urls.tsv').open('w') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(('file', 'url'))
        writer.writerows(sorted(manifest.items()))
    if args.supplements:
        other = {}
        for name in ('boarding-sources.tsv', 'mini-tokyo-sources.tsv', 'additional-sources.tsv'):
            with (CACHE / name).open() as f:
                other.update((r['file'], r['url']) for r in csv.DictReader(f, delimiter='\t'))
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda item: cached(*item, refresh=refresh), other.items()))
    print(f'{len(SPANS) * 2} holiday direction tables cached')


if __name__ == '__main__':
    main()
