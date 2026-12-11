# Tokyo 大回り route search

Find the largest sum of published operating kilometres a passenger can ride with one minimum-price adult ordinary JR paper ticket in the Tokyo metropolitan area. The project uses the JR rules and station distances to compute its own results. The distance search ignores clock time. A separate timetable calculation follows the 1,048.1 km route in both directions on 31 December 2026 and 1 January 2027. [Rulebook](RULES.md) · [Independent check against VLPI’s December 11 study](VLPI_AUDIT.md)

## Continuing from a fresh clone

Start here for the project scope and defaults. The rulebook records the ticket assumptions, the audit explains the distance and uniqueness results, and the New Year notes describe the timetable search and its transfer settings. The saved 13 itineraries use the **December 6, 2026 snapshot**. Incorporating the subsequent detailed overnight timetable is still open in this checkout. [Rules](RULES.md) · [Distance audit](AUDIT.md) · [New Year schedules and open timing question](NEW_YEAR_2026.md#departure-and-arrival-times)

From the repository root, run `python3 -B src/verify.py results/*.json` to check all saved distances using the Python standard library. To run the solver, rebuild the timetable or run the tests, install the two pinned Python packages. The required rail and timetable inputs are tracked in Git. The optional independent Farert distance comparison uses a separately downloaded database, with the exact revision, checksum and retrieval command documented. [Environment setup](#reproduce) · [Timetable rebuild](NEW_YEAR_2026.md#data-and-reproduction) · [Farert database](sources/farert/SOURCE.md)

## Current results

For a **¥160 total** and no timetable constraint, the 5 December 2026 search gives the following exact maxima across all 605 eligible station pairs and the train movements in the project. “Six-shape” means that the passenger passes the destination, completes one circuit and ends on returning to that station. The switch applies to the underlying ticket route. Under either option the project counts the full distance of an expressly authorized transfer, including a visit to 東京 or 新宿 also used elsewhere on the underlying route. [JR East’s two transfer provisions](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Passenger’s published JR East reply](https://x.com/lcL4O06tajVKf0O/status/1735217853916406214)

| Six-shape policy | Maximum ridden | Ticket | Fare distance | Station-by-station route |
|---|---:|---|---:|---|
| Off, the default | **1,048.1 km** | 馬橋 → 北小金 | 2.9 km via 新松戸 | [Default route](results/tokyo-registered.json) |
| Allowed | **1,058.0 km** | 本千葉 → 蘇我 | 2.4 km | [Route returning to 蘇我](results/tokyo-six-shape-allowed.json) |

Both maxima equal their solver upper bounds. Allowing a six-shape searches both classes and takes the larger maximum. The earlier calculation which *requires* a circuit ending at the destination is also available. All 605 pairs have a ¥160 adult ordinary paper fare on the input network. A longer candidate would have to use a movement or combination outside the certified search. The section distances, the 鶴見 example, and the remaining scope of a network-wide claim are documented in the [coverage audit](AUDIT.md). [JR East ordinary fare](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/02_setsu/09.html) · [Circuit-required route](results/tokyo-terminal.json)

### Is the longest route unique?

**1,048.1 km is unique up to reversing the whole journey** when a route is its ordered sequence of ridden stations, including pass-throughs and detours. Only 馬橋–北小金 attains it. The same station sequence allows three transfer choices at 新宿, listed in the audit. [Station sequence](results/tokyo-registered.json) · [Uniqueness proof and train choices](AUDIT.md#counting-every-maximum-route)

**1,058.0 km has exactly two station sequences** when six-shapes are allowed. Both start at 本千葉 and share the first 849.1 km to 蘇我. From there the same 208.9 km circuit via 安房鴨川 can be ridden in either direction. One leaves 蘇我 on the 外房線 towards 鎌取, the other on the 内房線 towards 浜野. [外房線 first](results/tokyo-six-shape-allowed.json) · [内房線 first](results/tokyo-six-shape-uchibo-first.json)

### Riding the 1,048.1 km route on New Year’s Eve 2026

The December 6 snapshot, checking waits that cross **03:00**, gives **7 efficient timings with tight transfers** (2-minute default) and **6 with relaxed transfers** (3-minute default). The earliest finishes from 馬橋 are **馬橋 06:34 → 北小金 13:08+1** and **馬橋 05:08 → 北小金 13:18+1**, respectively. The itinerary names each train’s signed destination, its 山手線 loop direction where applicable, and the minutes available at each change. Restricting every platform wait during **01:15–04:15** to the six announced sections changes the relaxed 05:08 finish to **15:11+1** on those same trains. The archived itineraries predate the detailed overnight timetable. [Times and overnight stops](NEW_YEAR_2026.md#departure-and-arrival-times) · [Train-by-train itineraries](results/new-year-2026-transfer-profiles.txt) · [JR East announcement, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

The 56 organized timetables contain 315,748 station calls with a sourced time for every applicable arrival and departure. JR’s December grids supply the service calendar. Yahoo!乗換案内 train stop lists and the pinned Mini Tokyo 3D holiday data supplement the clocks. For example, 903E arrives at 西船橋 at **10:10** and leaves at **10:15**. The dynamic program can change between 総武線各駅停車 and 総武快速線 at 船橋, 津田沼 or 稲毛. [Organized timetable and coverage](sources/timetables/new-year-2026/organized/README.md) · [Station-level comparison](results/new-year-2026-station-times.tsv) · [Transfer settings](data/tokyo-1048-transfer-times.tsv)

The legacy transfer allowances remain available for comparison. Their earlier results and walking-time evidence are recorded in the New Year notes. [Legacy itineraries with the revised times](results/new-year-2026-itineraries.txt) · [Walking evidence](NEW_YEAR_2026.md#evidence-for-the-walking-allowances)

### Free transfers at 神田 and 代々木

Every passenger-route search allows the documented 神田–東京 and 代々木–新宿 detours in either direction. At 東京, the 中央線快速 connects with the 上野東京ライン. At 新宿, the 中央線快速 can connect with the 山手線 or 埼京線, and the 埼京線 can also connect with the 中央・総武線各駅停車. Each qualifying change counts one out-and-back, adding 2.6 km at 神田 or 1.4 km at 代々木. [JR East Article 160-4](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Registered movements](data/tokyo-movements.tsv)

| `--kanda` | Six-shape off | Six-shape allowed | Train assumption |
|---|---:|---:|---|
| `regular` (default) | 1,048.1 km | 1,058.0 km | Documented no-supplement connection between the 中央快速 and 上野東京 lines at 東京. |
| `hypothetical` | [1,050.7 km](results/tokyo-kanda-hypothetical.json) | [1,060.6 km](results/tokyo-kanda-hypothetical-six-shape.json) | Assume a qualifying train can be used with transfers as close as 御茶ノ水 and 秋葉原. These are conditional upper bounds. |

The default 1,048.1 km route uses the 埼京線 connection at 新宿. The only additional movement enabled by `--kanda hypothetical` is the assumed 御茶ノ水–東京–秋葉原 connection in either direction. The audit records the stopping patterns and the effect of the other five junctions. [Junction audit](AUDIT.md)

### Other comparisons

| Additional calculation | Maximum | Changed condition |
|---|---:|---|
| Counterfactual restriction on excursion stations | [1,041.0 km off](results/tokyo-exclusive.json), [1,052.4 km allowed](results/tokyo-exclusive-six-shape-allowed.json) | Reserve every extra station on a transfer detour against use elsewhere. The off case turns at 御徒町 within the 日暮里–東京 section (+5.6 km). |
| [Simple station graph](results/tokyo-simple.json) | 1,035.4 km | Use ordinary fare-graph adjacencies without checking transfer platforms. |
| [Relaxed endpoint and train assumptions](results/tokyo-relaxed.json) | 1,048.1 km off, 1,058.0 km allowed | Treat named Article 160-2 endpoints as subjourney endpoints and include the seven hypothetical train movements. Every reversal still needs a permission. |

New witnesses record the 神田 setting in `kanda_policy`. The verifier treats a missing setting as `regular` and replays historical `off` witnesses under their original restriction. The route files contain both the ordered tariff stations used to test simplicity (`canonical`) and the expanded sequence used to total operating distance (`operating`). These include pass-through stations. The movement records identify where to change trains and which part of the route each permission replaces. All distances in the JSON are integers in tenths of a kilometre.

### The 1,048.1 km route

These are successive portions of the same witness. The first and fourth portions include the two turnbacks. The JSON supplies the intervening stations.

| Portion | Route through principal stations | Ridden km |
|---|---|---:|
| Mabashi → Nishi-Funabashi | Via Matsudo, Mikawashima, **Tokyo**, Nishi-Nippori, Tabata, Shinjuku, Nishi-Kokubunji, Musashi-Urawa, Akabane and Minami-Urawa | 150.4 |
| Nishi-Funabashi → Soga | Via Chiba, Sakura, Narita, Matsugishi, Narutō, Ōami and Awa-Kamogawa. Follow the Sotobō and Uchibō lines around the Bōsō Peninsula | 354.1 |
| Soga → Tokyo | Keiyō Line | 43.0 |
| Tokyo → Yokohama | Via Kinshichō, Akihabara, Kanda, Ochanomizu, Sendagaya, **Shinjuku**, Shibuya, Shinagawa, Kawasaki, Musashi-Kosugi and Shin-Kawasaki. Stay on the train past Tsurumi | 62.3 |
| Yokohama → Ōmiya | Via the Negishi Line to Ōfuna, then Chigasaki, Hashimoto, Hachiōji, Tachikawa, Haijima, Komagawa and the Kawagoe Line | 144.9 |
| Ōmiya → Kita-Kogane | Via Takasaki, Shin-Maebashi, Oyama, Tomobe and Abiko | 293.4 |

The underlying station-simple route is 1,035.1 km. Article 160-2(1) adds **11.6 km** by riding Mikawashima → Tokyo → Nishi-Nippori across the Nippori–Tokyo section in both directions. Article 160-4(2) adds **1.4 km** by riding Sendagaya → Shinjuku → Shibuya. The Shinjuku–Shibuya train skips Yoyogi. Their sum gives 1,048.1 km. These stations also occur elsewhere on this ride, which accounts for the effect of the exclusive-use assumption. [JR East branch rules](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Jōban service stopping pattern](sources/timetables/joban-in.html) · [Saikyō service stopping pattern](sources/timetables/saikyo-sotetsu.html)

### The 1,035.4 km route without turnbacks

This is a different route between the same ticket endpoints. Its 344 stations are all distinct. The principal stations appear in travel order below. [Full station list](results/tokyo-simple.json)

1. Mabashi → Matsudo → Nippori → Tabata → Ikebukuro → Shinjuku → Ochanomizu → Kanda → Akihabara → Kinshichō → Tokyo.
2. Tokyo → Soga via the Keiyō Line → Awa-Kamogawa → Ōami → Narutō → Matsugishi → Narita → Sakura → Chiba → Nishi-Funabashi.
3. Nishi-Funabashi → Minami-Urawa → Akabane → Musashi-Urawa → Nishi-Kokubunji → Tachikawa → Musashi-Kosugi → Shinagawa → Kawasaki → Shitte → Hamakawasaki → Tsurumi → Yokohama.
4. Yokohama → Ōfuna via the Negishi Line → Chigasaki → Hashimoto → Hachiōji → Haijima → Komagawa → Kawagoe → Ōmiya → Takasaki → Shin-Maebashi → Oyama → Tomobe → Abiko → Kita-Kogane.

### Alternative interpretations

An earlier solver result of 1,062.3 km included an unauthorized second turnaround at 鶴見. The relaxed profile allowed the rider to arrive from 新子安 and immediately leave towards 新子安 while joining two individually modeled movements. This added 14.2 km. The solver and verifier now check the actual arrival and departure sections at every join in every profile. The original itinerary is retained as a rejection test. [Rejected route and rule analysis](AUDIT.md)

The 1,058.0 km route from 本千葉 first reaches 蘇我 and later returns to finish there. Its 1,046.4 underlying km plus 11.6 km for the 日暮里–東京 turnback give the total. JR's published rule cuts the fare calculation at circuit closure. Passenger correspondence discussed below concerns other endpoints. The project therefore reports both six-shape policies. [Articles 67–68](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/02.html) · [Article 157](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/11.html)

### Published rides and the two Tokyo turnbacks

The Tokyo 大回り wiki gives **1,049.6 km** for Mabashi–Kita-Kogane and **1,060.6 km** for Hon-Chiba → Soga. Both combine Nippori–Tokyo–Nippori and Kanda–Tokyo–Kanda. In each reconstruction there is also an ordinary visit to Tokyo between the Sōbu rapid and Keiyō lines, making three visits in total. VLPI publishes the same 1,048.1 km route, station for station. [VLPI §9](https://vlpi.org/jr/#turnback) · [Independent replay](VLPI_AUDIT.md) [Published route table](https://wikiwiki.jp/omawari/最長大回り経路) · [Rider's Hon-Chiba route map](https://x.com/a_u_beo/status/1873549803734565280)

| Ticket endpoints | Logical route km for this witness | Nippori turnback | Kanda turnback | Ridden km | Evidence |
|---|---:|---:|---:|---:|---|
| Mabashi → Kita-Kogane | 1,035.4 | +11.6 | +2.6 | **1,049.6** | 78P reports riding it in 34 h 49 min on 31 December 2023–1 January 2024, including limited express Kaiji 2. The ordinary ticket then cost ¥150. [Firsthand account](https://jub7le8ep.hatenablog.jp/entry/2023-2024Detourain) |
| Hon-Chiba → Soga | 1,046.4 | +11.6 | +2.6 | **1,060.6** | The published route ends at Soga after first reaching it and circling the Bōsō Peninsula. With the same logical route and only the Nippori turnback, the result is **1,058.0 km**. [Route table](https://wikiwiki.jp/omawari/最長大回り経路) |

The documented Kanda movement changes at Tokyo from a Chūō limited express which passes Kanda to a train serving Akihabara. The rider boarded at Shinjuku. Ochanomizu and Kanda in its distance sequence are pass-through stations. An ordinary Chūō rapid and a Yamanote or Keihin-Tōhoku train which both stop at Kanda cannot qualify together. An Ueno–Tokyo Line train can skip Kanda without a supplement, but it also passes Akihabara and cannot serve this itinerary's Akihabara transfer. Kaiji requires a limited-express ticket in addition to the base ticket. [JR East ticket combinations](https://www.jreast.co.jp/kippu/03.html) · [Kaiji 2](sources/timetables/kaiji-2.html) · [Keihin-Tōhoku rapid](sources/timetables/keihin-tohoku-rapid.html) · [Chūō rapid](sources/timetables/chuo-rapid.html)

Applying Articles 160-2(1) and 160-4(2) to our **1,048.1 km** route supports its validity on the base ticket alone. The passenger stays inside the gates, uses the Nippori exception between the prescribed sides and changes at Shinjuku onto a Saikyō train that passes Yoyogi on the way to Shibuya. Its underlying route visits each station once. The published articles give each movement a separate permission, and the documented two-Tokyo-turnback trip supports applying more than one on the same journey. This is our reading of the terms. The passenger correspondence concerns a different itinerary. [JR East's clauses](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Saikyō stopping pattern](sources/timetables/saikyo-sotetsu.html) · [Rider's two-turnback inquiry](https://x.com/a_u_beo/status/1729807698433028305)

For the **1,058.0 and 1,060.6 km** cases the ticket question is the second arrival at Soga. Two published screenshots attributed to JR East concern different examples. The November reply accepts an Okachimachi → Akihabara ticket for a route which first passes Akihabara and later ends there. The December reply approves the Kita-Kogane–Mabashi detour and declines the proposed change involving Shin-Matsudo, citing the end of a one-way route at circuit closure. Neither reply addresses Hon-Chiba → Soga directly. [November question and reply](https://x.com/a_u_beo/status/1729807706326741065) · [December reply](https://x.com/lcL4O06tajVKf0O/status/1735217853916406214) · [JR East circular-journey guide](https://www.jreast.co.jp/kippu/08.html)

The [comparison program](src/compare_kaiji.py) reconstructs both published distances from our previously saved paths. With `--solve` it also considers a single paid Kaiji passing both 神田 and 代々木, with transfers at 東京 and 新宿. The optimum equals its bound at **1,050.7 km** with distinct logical stations and **1,060.6 km** with a circuit closing at the destination. [December 31 Kaiji 51](sources/timetables/kaiji-51.html) · [Dated connection and assumptions](VLPI_AUDIT.md) These two model results allow the Kaiji supplement and retain the minimum base fare.

## Reproduce

Use Python 3.12 and the [pinned OR-Tools version](requirements.txt). The source cache makes the calculation and route replay independent of live web access. A normal virtual environment can be prepared with the first two commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B src/solve.py --no-six-shape
.venv/bin/python -B src/solve.py --allow-six-shape
.venv/bin/python -B src/audit_ties.py
.venv/bin/python -B src/solve.py --kanda hypothetical --allow-six-shape
python3 -B src/verify.py results/*.json
python3 -B src/compare_kaiji.py --solve
python3 -B src/audit_vlpi.py --night
.venv/bin/python -B -m unittest discover -s tests -v
```

With no arguments the solver uses registered movements and six-shapes off. The legacy `--profile terminal` requires a six-shape. On this machine `.venv` is already populated. A Debian installation without `ensurepip` can instead use `python3 -m venv --without-pip .venv` followed by `pip3 --python .venv install -r requirements.txt`. Pass `--output PATH` to the solver to save a fresh witness and `--workers 1` for a single search worker. Tied routes can differ between runs. A successful solve requires CP-SAT's OPTIMAL status and equality between the independently summed integer objective and the solver's best bound. Before reporting or writing a result, the solver replays the route against the movement catalog. The same verifier can check a saved route and its metadata. Re-solving establishes the optimization bound.

## How the search works

1. Read the [Tokyo boundary inventory](data/tokyo-lines.tsv) against the pinned station catalog. Consecutive station differences in 営業キロ give **748 stations and 779 undirected sections**. Coincident station pairs with equal distance form one section. Disabled rail beyond Kururi is a dead end and cannot shorten any active station pair.
2. Run bounded Dijkstra from every station. Keep all distinct permitted endpoints within 3.0 operating km and omit the JR-ticket exception Kita-Senju–Ayase. The [29 Tokyo fixed-fare pairs](sources/jreast/tokyo-fixed-fares.tsv) all cost more than ¥160.
3. Give each directed train movement a start, end, ordered logical station sequence, mileage sequence and any literal endpoint requirements. The objective sums the lengths of the mileage sequences. A through train uses all its intermediate logical stations even when it has no platform there. A transfer rule can add distance while reserving the corresponding logical route only once. At a join the next movement must leave on a different section from the one just ridden.
4. For each eligible ticket pair make an artificial arc from destination back to origin, with zero ridden distance. Exactly one such arc must be used. OR-Tools' single-circuit constraint then selects one connected tour. Removing the artificial arc recovers a single directed open path. Nodes the circuit leaves idle have self-loops. A movement passing through an internal station requires that station's self-loop and consumes its exclusive internal-use capacity.
5. Conversely, adding the corresponding fare arc to any feasible path in the catalog yields a feasible circuit with identical distance. This proves that the optimization covers the declared model. If reversing the route preserves the profile and every movement has a reverse of equal weight and conditions, one orientation per unordered ticket pair suffices. The test suite checks the optimization against an independent exhaustive path enumeration, including asymmetric movements, disjoint cycles, through-station conflicts and endpoint guards.
6. For routes closing a circuit at the destination, use both ticket orientations and a second vertex for the final arrival. Require an earlier visit to the same destination and at most one use of each undirected logical section. Removing the fare arc yields exactly one ride ending at its second visit to that station.

## Scope of the Tokyo maximum

- **Distance coverage.** The independent database yields exactly the same 748 active stations, 779 sections and 605 fare pairs. Of the 779 section distances, 777 match directly and a Saitama Prefecture table confirms both remaining entries. [Distance audit and sources](AUDIT.md)
- **Train and rule coverage.** Each named turnback must satisfy its own branch, stopping and transfer conditions. Ordinary through trains whose assigned passenger operating km and occupied tariff stations follow an existing path add no search choices. This covers the reported tariff paths for しもうさ号 and むさしの号. A new published passenger section or a stopping pattern that enables a different exceptional transfer could change the maximum. [Section-by-section check and sources](AUDIT.md)
- **Clock time.** The maximum-distance proof is independent of train times. The dated calculation uses both holiday timetables, including published temporary trains. [New Year calculation](NEW_YEAR_2026.md) [Six overnight sections](sources/jreast/new-year-2026.tsv) · [JR East announcement, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

## Repository contents and upkeep

| Path | Purpose |
|---|---|
| [RULES.md](RULES.md) | All 13 fare-exception topics, general conditions, Tokyo area and branch rules. |
| [NEW_YEAR_2026.md](NEW_YEAR_2026.md) | New Year passenger timings, sources, transfer and waiting assumptions, and bounds for the six announced overnight services. |
| [AUDIT.md](AUDIT.md) | Exact sensitivity runs, connecting-service evidence, operating-distance cross-check and 神田 stopping-pattern survey. |
| [sources/farert](sources/farert/SOURCE.md) · [sources/saitama](sources/saitama/) | Independent distance database provenance and Saitama Prefecture’s operating-km table. |
| [sources/jreast](sources/jreast/) | Official Japanese browser text extracts with source URLs, current service notice, December overnight services and Tokyo fixed-fare figures. Text extracts omit diagrams. The rulebook links the originals. |
| [sources/timetables](sources/timetables/urls.tsv) | Cached official JR East December 2026 train-stop pages and their URL index. These establish service patterns. |
| [New Year timetable cache](sources/timetables/new-year-2026/) · [route spans](data/tokyo-1048-timetable-spans.tsv) | December source snapshots, signed destinations, [separate arrival and departure tables](sources/timetables/new-year-2026/organized/) and station occurrences served. |
| [Timetable fetcher](src/fetch_new_year.py) · [parser](src/new_year_trains.py) · [timing search](src/time_1048.py) · [tests](tests/test_new_year.py) | Rebuild the dated train list, print all efficient departure–arrival pairs and replay the saved train-by-train connections. |
| [sources/route-reports](sources/route-reports/index.tsv) | Published route totals, a first-person ride report, and the riders' posts, correspondence screenshots and map used for the Kaiji comparison. |
| [sources/jrcentral/validity.pdf](sources/jrcentral/validity.pdf) | Official JR Central parallel publication of Articles 154–171. [Original](https://railway.jr-central.co.jp/ticket-rule/cjr-regulation/_pdf/000044987.pdf) |
| [sources/jrwest/chapter3.pdf](sources/jrwest/chapter3.pdf) | Official JR West publication of the fares and charges chapter. [Original](https://www.jr-odekake.net/ticket/guide/assets/pdf/stipulation/2026/covenant2-03.pdf) |
| [sources/catalog](sources/catalog/provenance.json) | Pinned Kippu Navi cumulative operating distances, source revision and underlying timetable edition. |
| [data](data/) | Tokyo line boundaries, ordinary/exceptional movement definitions, Article 160-2 Tsurumi approach and exit tables, and sensitivity cases. |
| [src](src/) | Graph and pricing (`tokyo.py`), movement model and optimizer (`search.py`), command line (`solve.py`), and independent route replay (`verify.py`). |
| [tests](tests/test_routes.py) · [results](results/) | Regression tests, brute-force oracle, and ten station-level JSON witnesses, including both 1,058.0 km routes and two hypothetical 神田 comparisons. |

Cache useful downloaded and generated files inside this repository. Keep scratch files in a local temporary directory and remove them after use. The reusable dependency environment lives in ignored `.venv/`. Update this page and commit completed research or implementation changes to the local Git repository.
