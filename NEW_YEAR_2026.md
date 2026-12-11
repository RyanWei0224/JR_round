# Riding the 1,048.1 km route on 31 December 2026 and 1 January 2027

This December 6 calculation uses the December JR timetable and separate arrival and departure times from the organized stop records. Each row is an actual first-train departure on December 31 and a last-train arrival on January 1, in Japan Standard Time. For each direction, the search drops an earlier departure whenever a later train can finish at the same time or earlier. It follows all 356 station occurrences of the saved route, including the 日暮里–東京 and 代々木–新宿 turnbacks. The ticket is one ¥160 adult ordinary paper ticket. The trains below can all be ridden in ordinary cars without an additional charge. [Station sequence](results/tokyo-registered.json) · [JR East ticket combinations](https://www.jreast.co.jp/kippu/03.html)

## Departure and arrival times

The tight schedule allows **2 minutes** for an ordinary change of train. The relaxed schedule allows **3 minutes**, including changes between two different trains on the same line. Staying on a through train takes no transfer allowance. Both archived schedules require a wait crossing **03:00** to be at a station on one of the six announced sections. Under a six-section restriction on **every** platform wait overlapping 01:15–04:15, two of the train-by-train examples need different trains. The tight 06:34 from 馬橋 keeps its 13:08 finish. The relaxed 05:08 first reaches 北小金 at **15:11**, replacing 13:18. Run `python src/time_1048.py --six-sections-window --details` for complete replacement itineraries on the same snapshot. [Corrected train-by-train plans](results/new-year-2026-strict-window-corrections.txt) · [Overnight cross-check](VLPI_AUDIT.md) The file gives one complete set of trains for each efficient timing, including the time available and the minimum required at every change. [Train-by-train itineraries for both schedules](results/new-year-2026-transfer-profiles.txt) · [JR East overnight sections, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

| Setting | Direction | Dec 31 departure | Jan 1 arrival | Overnight station and wait |
|---|---|---:|---:|---|
| Tight | 馬橋 → 北小金 | 06:34 | 13:08 | 立川 23:50 (Dec 31)–03:59 |
| Tight | 馬橋 → 北小金 | 08:26 | 17:51 | 川崎 00:13–04:48 |
| Tight | 馬橋 → 北小金 | 10:53 | 18:21 | 東京 00:38–05:04 |
| Tight | 北小金 → 馬橋 | 09:43 | 19:45 | 東京 23:01 (Dec 31)–04:55 |
| Tight | 北小金 → 馬橋 | 11:48 | 20:36 | 新宿 00:20–04:57 |
| Tight | 北小金 → 馬橋 | 12:48 | 21:38 | 横浜 00:00–05:22 |
| Tight | 北小金 → 馬橋 | 15:29 | 22:53 | 八王子 00:04–04:53 |
| Relaxed | 馬橋 → 北小金 | 05:08 | 13:18 | 立川 23:37 (Dec 31)–03:59 |
| Relaxed | 馬橋 → 北小金 | 06:16 | 16:41 | 大船 23:57 (Dec 31)–05:10 |
| Relaxed | 馬橋 → 北小金 | 10:24 | 19:29 | 東京 00:38–05:04 |
| Relaxed | 北小金 → 馬橋 | 09:43 | 19:45 | 東京 23:19 (Dec 31)–04:55 |
| Relaxed | 北小金 → 馬橋 | 12:48 | 21:55 | 横浜 00:00–05:22 |
| Relaxed | 北小金 → 馬橋 | 15:29 | 23:43 | 八王子 00:04–04:53 |

The backward search and the independent forward audit agree for every feasible first departure under both settings. The plans give the signed destination at boarding. 山手線 shows 内回り or 外回り, the station-specific 方面, and a terminus when JR lists one. 環状運転 is JR’s label for circular service. [Boarding guides](sources/timetables/new-year-2026/boarding-sources.tsv) · [Endpoint checks](sources/timetables/new-year-2026/endpoint-checks.tsv) · [Forward audit](src/audit_new_year.py)

JR East schedules the full overnight timetable for publication from December 7. An optimistic bound allows instantaneous rides on the announced sections from midnight through 06:00. It reproduces all seven tight departure–arrival pairs. Under relaxed transfers, the 10:24 from 馬橋 could finish as early as 18:21 (currently 19:29), and the 11:48 from 北小金 could finish as early as 20:46, appearing as an additional efficient departure. The table above includes only journeys with scheduled trains. [JR East winter notice, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8) · [Overnight bound calculation](src/time_1048.py)

### Earliest intermediate arrivals and delay margins

For each reported departure the dynamic program first finds the earliest possible finish. Among plans with that finish it minimizes the sum of the times at all 356 station occurrences, weighting each occurrence equally. If two plans tie on both measures, it chooses the one with fewer boardings. This gives every station its individual earliest time whenever those times can all be achieved on one trip. Where earlier arrivals conflict, the selected plan minimizes the total minutes later than the individual minima. For a skipped station with no published passing time, the next timed stop gives an upper bound on when the passenger has passed it. Every scheduled boarding and alighting in the 13 itineraries has its own sourced event time. [Dynamic program](src/time_1048.py) · [Verified arrivals and dated sources](sources/timetables/new-year-2026/station-arrivals.tsv)

The station report compares each selected time with the earliest time attainable there on **any complete itinerary with the same first departure and final arrival**. The audit joins forward reachability with the earliest finish available after taking each train segment. The report marks each route occurrence as a departure, arrival or pass-by bound. A difference of zero means the plan meets that occurrence’s individual minimum. The train-by-train report separately shows how many minutes each connection can lose after allowing for the walk. [Every station and its individual minimum](results/new-year-2026-station-times.tsv) · [Train-by-train margins](results/new-year-2026-transfer-profiles.txt)

The 07:50 中央特快 767T 高尾行 from 新宿 reaches 国分寺 at 08:11. The 08:13 快速 765T 青梅行 reaches 西国分寺 at 08:14, leaving three minutes for the 08:17 武蔵野線 departure. [JR Chūō holiday timetable](https://timetables.jreast.co.jp/2612/timetable-v/658d2.html) · [Dated connections](sources/timetables/new-year-2026/additional-sources.tsv)

#### 西船橋 to 千葉 on the Sōbu local and rapid lines

The search includes ordinary-car 総武快速線 between 船橋 and 千葉, with transfers at 船橋, 津田沼 and 稲毛. The rapid passes 西船橋. JR lists しもうさ号 903E at 西船橋 in a departure row at 10:15. Its dated arrival is 10:10. With the two-minute tight transfer, the 10:12 local 千葉行 reaches 千葉 at 10:36. Changing from this local at 船橋 (10:15 arrival) to the 10:21 rapid 君津行 also reaches 千葉 at 10:36. [JR train 903E](https://timetables.jreast.co.jp/2612/train/030/032291.html) · [Dated arrivals and rapid checks](sources/timetables/new-year-2026/additional-sources.tsv) · [JR Sōbu rapid timetable](https://timetables.jreast.co.jp/2612/timetable-v/222u2.html)

| Setting | 馬橋 departure | Selected 千葉 arrival | Earliest 千葉 arrival compatible with the same finish |
|---|---:|---:|---:|
| Tight | 06:34 | 10:36 | 10:36 |
| Tight | 08:26 | 12:36 | 12:36 |
| Tight | 10:53 | 14:56 | 14:55 |
| Relaxed | 05:08 | 09:43 | 09:43 |
| Relaxed | 06:16 | 10:46 | 10:46 |
| Relaxed | 10:24 | 14:46 | 14:45 |

On the relaxed 10:24 departure from 馬橋, local 1318B leaves 西船橋 at 14:22, arrives at 津田沼 at 14:30 and departs at 14:31. Staying aboard reaches 千葉 at 14:46. Changing to 快速 1419F 千葉行 at 14:34 leaves four minutes for the change and reaches 千葉 at 14:45. Both options reach 北小金 at 19:29 on January 1. The selected local serves intervening stations earlier under the station-time objective. The last column holds both the first departure and the final 北小金 arrival fixed. [Station-by-station audit](results/new-year-2026-station-times.tsv)

### Walking assumptions for the two schedules

The longer allowances below apply in both directions, only between the specified services. They are planning choices. In particular, 7 minutes for the 京葉線 walk and 3 minutes at 大宮 are deliberately tight. Jorudan gives 13 minutes for 京葉線 ↔ 総武快速線 and the 大宮 walking guides give roughly 5–6 minutes. At 武蔵小杉 a timed walk between 南武線 and 横須賀線 took 6–7 minutes. [京葉線 walk](https://mb.jorudan.co.jp/os/noritxt/tokyo/keiyo_line-yokosuka_line.html) · [大宮 walk](https://wadattsu261.com/content/omiya-saikyo-kawagoe-utsunomiya-takasakiline-transfer-information/) · [武蔵小杉 walk](https://musashikosugi-sundemita.com/jr-station-transfer/)

| Tight / relaxed minutes | Stations and transfers |
|---|---|
| 7 / 13 | 東京, 京葉線 ↔ 総武快速線 |
| 6 / 8 | 武蔵小杉, 南武線 ↔ 横須賀線・湘南新宿ライン |
| 4 / 6 | 小山, 両毛線 ↔ 水戸線 |
| 3 / 6 | 大宮, 川越線 ↔ 高崎線 |
| 3 / 5 | 千葉, 総武各停 ↔ 総武本線・総武快速・成田線. 新宿, 埼京・湘南新宿 ↔ 山手・中央総武各停 |
| 3 / 4 | 北千住, 常磐各停 ↔ 常磐快速 |
| 2 / 4 | 東京's surface turnback, 新宿's 中央快速 transfers, and the listed platform changes at 松戸, 上野, 池袋, 武蔵浦和, 赤羽, 西船橋, 大網, 蘇我, 錦糸町, 品川, 川崎 and 茅ケ崎 |

The table of exceptions specifies each pair of lines and each visit to the station. In particular, the two visits to 東京 have different walks. The photographed 新宿 guides give about 2 minutes from 中央快速 and 3 minutes between the 埼京 and 山手・中央総武 platforms. The other allowances reflect census walking times, firsthand guides or station layouts. A station map locates the platforms but does not establish a walking time for a particular train. [Exact exceptions](data/tokyo-1048-transfer-times.tsv) · [新宿, 中央快速](https://wadattsu261.com/content/shinjuku-jrchuo-ome-yamanote-chuoslowline-transfer-information/) · [新宿, 埼京線](https://wadattsu261.com/content/shinjuku-jrsaikyo-shonanshinjukuline-yamanote-chuoslowline-transfer-information/) · [MLIT platform tables](https://www.mlit.go.jp/common/001179750.pdf#page=199) · [Cached sources and URLs](sources/timetables/new-year-2026/additional-sources.tsv)

## Historical December 5 calculation

The following timings, sensitivity checks and route comparisons describe the original calculation with selected arrival checks. Its code, source data and output files are preserved at Git commit `213ddf6`. The legacy transfer allowances applied to the updated timetable produce the current legacy file. [Current legacy train-by-train file](results/new-year-2026-itineraries.txt)

### Earlier calculation with station-wide estimates

The six timings and sensitivity examples below use the earlier `--profile legacy` settings. The current travel choices are in the two-schedule table above.

The archived table identifies the wait that crosses 03:00 and requires that station to be on one of the six sections in JR East’s announcement. Each row names the station used by the saved itinerary and the section that qualifies it. Times from 00:00 onward in the wait column fall on January 1. [JR East winter notice, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

| Direction | December 31 departure | January 1 arrival | Overnight wait | Announced service at the station |
|---|---:|---:|---|---|
| 馬橋 → 北小金 | 06:16 | 13:28 | 立川 00:29–03:59 | 中央線快速 三鷹–高尾 |
| 馬橋 → 北小金 | 08:11 | 17:51 | 品川 00:25–04:35 | 山手線 |
| 馬橋 → 北小金 | 10:06 | 19:40 | 東京 00:38–05:04 | 山手線 |
| 北小金 → 馬橋 | 09:43 | 20:06 | 東京 00:29–04:55 | 山手線 |
| 北小金 → 馬橋 | 10:50 | 21:08 | 川崎 00:21–04:34 | 京浜東北・根岸線 桜木町–大宮 |
| 北小金 → 馬橋 | 12:48 | 23:25 | 大船 23:47–04:43 | 横須賀線 横浜–逗子 |

The 06:16 itinerary waits at **立川**, then boards the January 1 **快速 武蔵御嶽神社初日の出号** (9545M) at **03:59**. It reaches **拝島 at 04:10** and connects to the **05:01** train for 川越, which changes number at 高麗川. JR lists the sunrise rapid as entirely unreserved. The other itineraries also use ordinary cars on local, rapid or special rapid services. The saved instructions show every train number and transfer. A slash joins train numbers for a through ride. [JR East winter notice, p. 7](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=7) · [JR Ōme Line timetable](https://timetables.jreast.co.jp/2612/timetable-v/652d2.html)

### Why the 2022–23 rider could spend the night at 成田

藻虾’s video shows **北小金 05:58 → 成田 00:40–05:24 → 馬橋 16:38** over the 2022–23 New Year. The rider’s captions give **637.8 km at 成田** and **1,035.4 km at 馬橋**. The line list goes via 西船橋 and 千葉 to 成田, then around the Bōsō Peninsula via 安房鴨川 to 蘇我. The repo's 1,035.4 km station sequence has the same intermediate distances. The **1,048.1 km** route from 北小金 reaches 蘇我 first, then 安房鴨川 at **663.0 km**, then 成田 at **849.9 km**. [Rider’s original video](https://www.bilibili.com/video/BV1nd4y1H7E9/) · [Five timestamped frames](sources/route-reports/amanoshrimp-2023-frames.jpg) · [Source timestamps and route description](sources/route-reports/amanoshrimp-2023.json) · [1,035.4 km sequence](results/tokyo-simple.json) · [1,048.1 km sequence](results/tokyo-registered.json)

On December 31, 2026, even allowing instantaneous transfers gives **22:17** as the earliest attainable arrival at 安房鴨川 on the longer route. The last northbound 外房線 train is **1226M at 21:21**. The additional overnight services in the winter notice cover other sections. With the stated walking allowances, the earliest 成田 arrival on the full route is **14:25 on January 1**. A **05:58** start is possible that year too. It finishes at 馬橋 at **20:06**, tied by the **09:43** start. The historical table therefore lists 09:43. The updated timetable gives 19:45 for both starts under the legacy transfer settings. [JR 内房線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/221d2.html) · [JR 外房線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/220u2.html) · [Announced overnight sections](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

The search can leave a train at 成田 and wait until morning while other trains continue. A regression test puts an evening train there that strands the passenger at a closed station and checks that the solver chooses the morning connection at 成田. An independent forward calculation keeps every first departure reachable on each train and admits later boardings at open stations. Its earliest arrival for every feasible first departure matches the backward search in both directions and at three intermediate stations in the reverse direction. The check also passes with zero walking time. Both searches use the same JR train data and walking allowances. [Forward audit](src/audit_new_year.py) · [Tests](tests/test_new_year.py)

The audit also found a train-data error at **大崎**. JR’s 山手線 line table ends each lap there. Some trains continue immediately with a different number. The parser now uses the destination shown at 渋谷 or 品川 and matches the continuing working at 大崎. For example, **706G becomes 806G at 08:42** on platform 1, with the same arrival and departure minute. The former parser could require a needless transfer or miss the train. The fix changes individual legs and preserves all six endpoint pairs above. [JR train 706G/806G](https://timetables.jreast.co.jp/2612/train/015/015741.html) · [渋谷 departure guide](https://timetables.jreast.co.jp/2612/timetable/tt0808/0808061.html) · [品川 departure guide](https://timetables.jreast.co.jp/2612/timetable/tt0788/0788051.html)

### Which times can still change?

JR East specifies a holiday timetable from December 30 through January 3. For six overnight services it gives sections, approximate times and frequencies. It says detailed times will enter Digital JR Timetable and JR East app journey searches **from December 7**. The cached December 5 planners reproduce the Ōme rapid and the listed final arrivals. Queries at representative times for the other overnight trains still showed only regular service. [JR East winter notice, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8) · [Dated overnight checks](sources/timetables/new-year-2026/additional-sources.tsv) · [Dated arrival checks](sources/timetables/new-year-2026/endpoint-checks.tsv)

To bound the effect of missing times, a second run allows instantaneous rides every minute from 00:00 through 06:00 on the route sections the six announced services could cover. It retains the same change times and waiting policy. The result matches the scheduled pairs except **馬橋 10:06 → 北小金 19:40**. For that start, the earliest arrival in the optimistic run is **19:29**. The relevant 北小金 trains on the January 1 holiday table arrive at 19:29 and 19:40 with no intervening arrival. Only 19:40 has a complete itinerary in this snapshot. [JR Jōban local timetable](https://timetables.jreast.co.jp/2612/timetable-v/641u2.html) · [Bound calculation](src/time_1048.py)

A later departure can also eliminate an earlier departure by tying its finish. For 馬橋 starts after 08:11 through 10:06, even the optimistic run first reaches the 京葉線 platforms at 東京 at 23:59 or later. The last 総武快速 departure towards 錦糸町 is 00:01 and the first morning departure is 05:04. With the 13-minute transfer used here, all viable starts in this interval can do at best what the 10:06 start does from 東京. The program's `--keiyo-arrival` option reproduces this intermediate check. [JR Sōbu rapid timetable](https://timetables.jreast.co.jp/2612/timetable-v/222u2.html)

### What counts as a connection

- Article 155 allows a passenger who has already entered to continue after the ticket's validity expires while the journey remains continuous. A temporary exit directed by JR requires using its designated onward train. The December 6 search requires a wait spanning 03:00 to be at a station on the six announced sections. It expands the sections using JR’s station rows and excludes 東千葉, which the announcement says the trains pass. 橋本 and 木更津 permit ordinary transfers while trains are running. The implementation uses 03:00 to identify a wait spanning the overnight gap. This is a timetable convention for the calculation. [JR East Articles 154–155](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/)
- At 東京 the search uses **13 minutes** for 京葉線 ↔ 総武快速線. Jorudan gives that standard time for the platform-to-platform walk in both directions. JR East lists 20 minutes for 京葉線 under its Shinkansen transfer heading. The earlier run used 20 as a planning assumption. [Jorudan, 京葉 → 総武快速](https://mb.jorudan.co.jp/os/noritxt/tokyo/keiyo_line-yokosuka_line.html) · [Jorudan, 総武快速 → 京葉](https://mb.jorudan.co.jp/os/noritxt/tokyo/yokosuka_line-keiyo_line.html) · [JR East, 東京 station](https://www.jreast.co.jp/estation/stations/1039.html) · [Cached transfer guides](sources/timetables/new-year-2026/transfers/)
- The decisive connection on the 06:16 departure is 京葉線 1832Y arriving at 東京 at **19:16**, followed by 総武快速線 1891F leaving at **19:34**. This gives 18 minutes. With an allowance of 18 minutes the passenger reaches 北小金 at 13:28 the next day. At 19 minutes the earliest finish for the same start moves to 16:41. With the 13-minute standard the 06:16 start therefore supersedes 05:08 under the later-departure rule. [JR 京葉線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/624u2.html) · [JR 総武快速線 timetable](https://timetables.jreast.co.jp/2612/timetable-v/222u2.html)
- The other walking allowances are model estimates, including 10 minutes at 武蔵小杉 for a change of line, 7 at 北千住 and 5 at 新宿. Most other changes take 1–5 minutes in the model. Where JR prints only a departure minute at an intermediate station, the program uses a verified dated arrival when available and otherwise uses that departure minute for alighting. Faster walks, platform assignments or an earlier actual arrival can change which connections work. Each saved final arrival was checked separately against a January 1 journey planner. [All transfer allowances](src/time_1048.py) · [Endpoint checks and URLs](sources/timetables/new-year-2026/endpoint-checks.tsv)
- At the 新宿 turn, at least one train must skip 代々木. On the separate 日暮里–東京 detour, the default permits in-gate changes along the authorized section between the prescribed sides. This models the geographical riding permission in Article 160-2(1). Requiring a single train on each side of 東京 is a stricter preference. Running `--direct-nippori` with the overnight-service waiting policy then gives 馬橋 starts 05:57 → 13:28, 08:11 → 17:51 and 10:06 → 19:40. The reverse pairs become 09:43 → 20:16, 10:50 → 21:20 and 12:48 → 23:25. [JR East Articles 160-2 and 160-4](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html)

### Evidence for the walking allowances

The original 7 minutes at 北千住, 6 at 大宮 and 4 at 秋葉原 were planning estimates entered directly in the solver. The following sources give walking times for particular platforms and directions.

| Station and change | Walking-time evidence |
|---|---|
| 北千住, 常磐線各駅停車 → 常磐線快速 | The 2015 metropolitan transport census gives 3.0 minutes off-peak and 3.4 at peak from local platforms 1/2 to rapid platforms 2/3 (row 10112). A photographed guide estimates 2–3 minutes from the rapid platforms to the 千代田線 platforms used by local trains. [MLIT, printed p. 192](https://www.mlit.go.jp/common/001179750.pdf#page=200) · [Rapid to local platform walk](https://wadattsu261.com/content/kitasenju-jrjoban-metrochiyodaline-transfer-information/) |
| 大宮, 川越線 ↔ 高崎線 | The walk between the underground and surface platforms goes via the second-floor concourse. The photographed guides estimate at least 5–6 minutes from 川越線 and about 5 minutes at the quickest in the reverse direction. [川越線 → 高崎線](https://wadattsu261.com/content/omiya-saikyo-kawagoe-utsunomiya-takasakiline-transfer-information/) · [高崎線 → 川越線](https://wadattsu261.com/content/omiya-takasaki-shonanshinjukuline-saikyo-kawagoe-transfer-information/) |
| 秋葉原, 総武線各駅停車 ↔ 山手線 or 京浜東北線 | The same census gives 0.9–1.5 minutes across the platform pairs and periods in rows 10009–10014. [MLIT, printed p. 191](https://www.mlit.go.jp/common/001179750.pdf#page=199) |

The six saved itineraries make no transfer at 北千住. Their scheduled connections at 大宮 range from 8 to 42 minutes. A full search in both directions gives the same six departure–arrival pairs with the 北千住 and 大宮 allowances both reduced to zero. Setting 北千住 to 3 minutes, 大宮 to 5 and 秋葉原 to 2 also gives the same six pairs. All other allowances in these runs keep their default values.

Other stations can affect the result. In a sensitivity test, capping every transfer allowance at 2 minutes except the 13-minute 京葉線 ↔ 総武快速線 transfer at 東京 gives a 馬橋 06:34 → 北小金 13:08+1 itinerary. It requires several short connections, including 上野 07:01 → 07:03 and 新宿 20:16 → 20:18. The walking feasibility of this itinerary has yet to be verified.

## Data and reproduction

The source cache contains both holiday directions for 28 services, station boards, whole-train stop data, the winter notice and dated cross-checks. The organized export gives both civil-time fields, their evidence, and coverage counts. The revised calendar applies 臨停 variants only on their advertised dates. The parser applies the operating day, reconciles changed-time columns with their ordinary counterparts, and links through trains across timetable columns and line boundaries. The route-span file identifies each occurrence of a station separately. This distinguishes, for example, changing at 東京 on the 日暮里 detour from the later transfer at the 京葉 platforms. [Organized timetable and source matching](sources/timetables/new-year-2026/organized/README.md) · [JR source manifest](sources/timetables/new-year-2026/urls.tsv) · [Other cached URLs](sources/timetables/new-year-2026/additional-sources.tsv) · [Route spans](data/tokyo-1048-timetable-spans.tsv) · [Timetable parser](src/new_year_trains.py)

The search works backwards along the fixed route. For each boardable train it tries every later attainable stop on that train, then looks up the best onward arrival subject to walking time, train type and overnight access. It retains the earliest end time for each actual start and scans the starts from latest to earliest, keeping an arrival only if it is strictly earlier than all those already kept. The tests replay each saved leg against dated train calls, verify the 国分寺 overtake and exercise conflicting intermediate arrival times in both directions. The following commands use the repository's Python environment.

```sh
.venv/bin/python -B src/build_new_year_timetable.py
.venv/bin/python -B src/time_1048.py
.venv/bin/python -B src/time_1048.py --details > results/new-year-2026-transfer-profiles.txt
.venv/bin/python -B src/audit_new_year.py --station-times > results/new-year-2026-station-times.tsv
.venv/bin/python -B src/audit_new_year.py --profile tight
.venv/bin/python -B src/audit_new_year.py --profile relaxed
.venv/bin/python -B src/time_1048.py --bound-overnight
.venv/bin/python -B src/time_1048.py --profile legacy --details
.venv/bin/python -B src/audit_new_year.py
.venv/bin/python -B src/audit_new_year.py --zero-change
.venv/bin/python -B src/audit_new_year.py --departure 05:58
.venv/bin/python -B src/time_1048.py --profile legacy --bound-overnight --keiyo-arrival
.venv/bin/python -B -m unittest discover -s tests -v
```

The fetcher can restore the December line tables with `src/fetch_new_year.py`. Use `--supplements` to restore the files in the boarding, Mini Tokyo 3D and dated-check manifests. Yahoo board and train JSON archives include their original URLs. To supplement a new organized snapshot, run `src/fetch_new_year_stops.py`, rebuild the exports, then use `src/fetch_new_year_stops.py --dated` for remaining date-specific gaps and rebuild. The optional `--refresh` on the JR fetcher replaces the corresponding snapshot files. JR specifically names its app and Digital JR Timetable for the December 7 release, so a refreshed ordinary line table can still need separate dated night-train data. [Fetcher](src/fetch_new_year.py) · [Cached winter notice](sources/timetables/new-year-2026/winter.pdf)
