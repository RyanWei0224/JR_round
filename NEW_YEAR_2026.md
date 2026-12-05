# Riding the 1,048.1 km route on 31 December 2026 and 1 January 2027

Timetable snapshot checked on 5 December 2026. Each row is an actual first-train departure on December 31 and a last-train arrival on January 1, in Japan Standard Time. For each direction, the search drops an earlier departure whenever a later train can finish at the same time or earlier. It follows all 356 station occurrences of the saved route, including the 日暮里–東京 and 代々木–新宿 turnbacks. The ticket is one ¥160 adult ordinary paper ticket. The trains below can all be ridden in ordinary cars without an additional charge. [Station sequence](results/tokyo-registered.json) · [JR East ticket combinations](https://www.jreast.co.jp/kippu/03.html)

## Departure and arrival times

An overnight wait must be at a station served on one of the six sections in JR East’s announcement. Each row names the station used by the saved itinerary and the section that qualifies it. Times from 00:00 onward in the wait column fall on January 1. [JR East winter notice, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

| Direction | December 31 departure | January 1 arrival | Overnight wait | Announced service at the station |
|---|---:|---:|---|---|
| 馬橋 → 北小金 | 06:16 | 13:28 | 立川 00:33–03:59 | 中央線快速 三鷹–高尾 |
| 馬橋 → 北小金 | 08:11 | 17:51 | 品川 00:25–04:35 | 山手線 |
| 馬橋 → 北小金 | 10:06 | 19:40 | 東京 00:38–05:04 | 山手線 |
| 北小金 → 馬橋 | 09:43 | 20:06 | 東京 00:29–04:55 | 山手線 |
| 北小金 → 馬橋 | 10:50 | 21:08 | 川崎 00:21–04:34 | 京浜東北・根岸線 桜木町–大宮 |
| 北小金 → 馬橋 | 12:48 | 23:25 | 大船 23:47–04:43 | 横須賀線 横浜–逗子 |

The 06:16 itinerary waits at **立川**, then boards the January 1 **快速 武蔵御嶽神社初日の出号** (9545M) at **03:59**. It reaches **拝島 at 04:10** and connects to the **05:01** train for 川越, which changes number at 高麗川. JR lists the sunrise rapid as entirely unreserved. The other itineraries also use ordinary cars on local, rapid or special rapid services. The saved instructions show every train number and transfer. A slash joins train numbers for a through ride. [JR East winter notice, p. 7](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=7) · [JR Ōme Line timetable](https://timetables.jreast.co.jp/2612/timetable-v/652d2.html) · [All six itineraries](results/new-year-2026-itineraries.txt)

## Which times can still change?

JR East specifies a holiday timetable from December 30 through January 3. For six overnight services it gives sections, approximate times and frequencies. It says detailed times will enter Digital JR Timetable and JR East app journey searches **from December 7**. The cached December 5 planners reproduce the Ōme rapid and the listed final arrivals. Queries at representative times for the other overnight trains still showed only regular service. [JR East winter notice, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8) · [Dated overnight checks](sources/timetables/new-year-2026/additional-sources.tsv) · [Dated arrival checks](sources/timetables/new-year-2026/endpoint-checks.tsv)

To bound the effect of missing times, a second run allows instantaneous rides every minute from 00:00 through 06:00 on the route sections the six announced services could cover. It retains the same change times and waiting policy. The result matches the scheduled pairs except **馬橋 10:06 → 北小金 19:40**. For that start, the earliest arrival in the optimistic run is **19:29**. The relevant 北小金 trains on the January 1 holiday table arrive at 19:29 and 19:40 with no intervening arrival. Only 19:40 has a complete itinerary in this snapshot. [JR Jōban local timetable](https://timetables.jreast.co.jp/2612/timetable-v/641u2.html) · [Bound calculation](src/time_1048.py)

A later departure can also eliminate an earlier departure by tying its finish. For 馬橋 starts after 08:11 through 10:06, even the optimistic run first reaches the 京葉線 platforms at 東京 at 23:59 or later. The last 総武快速 departure towards 錦糸町 is 00:01 and the first morning departure is 05:04. With the 13-minute transfer used here, all viable starts in this interval can do at best what the 10:06 start does from 東京. The program's `--keiyo-arrival` option reproduces this intermediate check. [JR Sōbu rapid timetable](https://timetables.jreast.co.jp/2612/timetable-v/222u2.html)

## What counts as a connection

- Article 155 allows a passenger who has already entered to continue after the ticket's validity expires while the journey remains continuous. A temporary exit directed by JR requires using its designated onward train. The search permits waiting across the gap between the night and morning services only at a station on the six announced sections. It expands the sections using JR’s station rows and excludes 東千葉, which the announcement says the trains pass. 橋本 and 木更津 permit ordinary transfers while trains are running. The implementation uses 03:00 to identify a wait spanning the overnight gap. This is a timetable convention for the calculation. [JR East Articles 154–155](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/)
- At 東京 the search uses **13 minutes** for 京葉線 ↔ 総武快速線. Jorudan gives that standard time for the platform-to-platform walk in both directions. JR East lists 20 minutes for 京葉線 under its Shinkansen transfer heading. The earlier run used 20 as a planning assumption. [Jorudan, 京葉 → 総武快速](https://mb.jorudan.co.jp/os/noritxt/tokyo/keiyo_line-yokosuka_line.html) · [Jorudan, 総武快速 → 京葉](https://mb.jorudan.co.jp/os/noritxt/tokyo/yokosuka_line-keiyo_line.html) · [JR East, 東京 station](https://www.jreast.co.jp/estation/stations/1039.html) · [Cached transfer guides](sources/timetables/new-year-2026/transfers/)
- The decisive connection on the 06:16 departure is 京葉線 1832Y arriving at 東京 at **19:16**, followed by 総武快速線 1891F leaving at **19:34**. This gives 18 minutes. With an allowance of 18 minutes the passenger reaches 北小金 at 13:28 the next day. At 19 minutes the earliest finish for the same start moves to 16:41. With the 13-minute standard the 06:16 start therefore supersedes 05:08 under the later-departure rule. [JR 京葉線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/624u2.html) · [JR 総武快速線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/222u2.html)
- The other walking allowances are model estimates, including 10 minutes at 武蔵小杉 for a change of line, 7 at 北千住 and 5 at 新宿. Most other changes take 1–5 minutes in the model. Where JR prints only a departure minute at an intermediate station, the program also uses that minute for alighting. Faster walks, platform assignments or an earlier actual arrival can change which connections work. Each saved final arrival was checked separately against a January 1 journey planner. [All transfer allowances](src/time_1048.py) · [Endpoint checks and URLs](sources/timetables/new-year-2026/endpoint-checks.tsv)
- At the 新宿 turn, at least one train must skip 代々木. On the separate 日暮里–東京 detour, the default permits in-gate changes along the authorized section between the prescribed sides. This models the geographical riding permission in Article 160-2(1). Requiring a single train on each side of 東京 is a stricter preference. Running `--direct-nippori` with the overnight-service waiting policy then gives 馬橋 starts 05:57 → 13:28, 08:11 → 17:51 and 10:06 → 19:40. The reverse pairs become 09:43 → 20:16, 10:50 → 21:20 and 12:48 → 23:25. [JR East Articles 160-2 and 160-4](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html)

## Data and reproduction

The source cache contains both holiday directions for 28 services, station indexes, the winter notice and dated cross-checks. The parser applies the operating day, reconciles changed-time columns with their ordinary counterparts, and links through trains across timetable columns and line boundaries. The route-span file identifies each occurrence of a station separately. This distinguishes, for example, changing at 東京 on the 日暮里 detour from the later transfer at the 京葉 platforms. [JR source manifest](sources/timetables/new-year-2026/urls.tsv) · [Other cached URLs](sources/timetables/new-year-2026/additional-sources.tsv) · [Route spans](data/tokyo-1048-timetable-spans.tsv) · [Timetable parser](src/new_year_trains.py)

The search works backwards along the fixed route. For each boardable train it tries every later attainable stop on that train, then looks up the best onward arrival subject to walking time, train type and overnight access. It retains the earliest end time for each actual start and scans the starts from latest to earliest, keeping an arrival only if it is strictly earlier than all those already kept. The tests replay each saved leg against dated train calls. The following commands use the repository's Python environment.

```sh
.venv/bin/python -B src/time_1048.py
.venv/bin/python -B src/time_1048.py --details
.venv/bin/python -B src/time_1048.py --bound-overnight
.venv/bin/python -B src/time_1048.py --bound-overnight --keiyo-arrival
.venv/bin/python -B -m unittest discover -s tests -v
```

The fetcher can restore the December line tables with `src/fetch_new_year.py`. Its optional `--refresh` replaces the timetable snapshot. JR specifically names its app and Digital JR Timetable for the December 7 release, so a refreshed ordinary line table can still need separate dated night-train data. [Fetcher](src/fetch_new_year.py) · [Cached winter notice](sources/timetables/new-year-2026/winter.pdf)
