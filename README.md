# Tokyo 大回り route search

Find the largest sum of published operating kilometres a passenger can ride with one minimum-price adult ordinary JR paper ticket in the Tokyo metropolitan area. The project uses the JR rules and station distances to compute its own results. The current search ignores departure times, connections in clock time and the number of midnights crossed, as requested. [Rulebook](RULES.md)

## Current results

On the 5 December 2026 data snapshot the model with registered train movements gives **1,048.1 km from Mabashi (馬橋) to Kita-Kogane (北小金) for ¥160**. The pricing path is Mabashi → Shin-Matsudo → Kita-Kogane, **1.6 + 1.3 = 2.9 km**. All 605 eligible unordered fare pairs on the input graph enter the same optimization. The two endpoints need not be adjacent. The solver certifies the maximum for each model below. Establishing the unrestricted JR maximum still requires the coverage and interpretation checks below.

| Model and saved route | Maximum | Meaning |
|---|---:|---|
| [Registered train movements](results/tokyo-registered.json) | **1,048.1 km** | Four through movements replace unusable platform transfers. Specified off-route movements are expanded into ridden sections with direction and endpoint conditions. A separately authorized excursion may overlap another part of the ride. |
| [Exclusive use of excursion stations](results/tokyo-exclusive.json) | **1,035.4 km** | Also reserves every extra station in an excursion against use elsewhere. The winning route uses no exceptional movement at all, making it a timetable-free candidate independent of the overlap interpretation. |
| [Simple station graph](results/tokyo-simple.json) | **1,035.4 km** | Reference calculation using all ordinary fare-graph adjacencies and a station-simple ride. The calculation by itself does not check platforms. |
| [Relaxed conditions](results/tokyo-relaxed.json) | **1,062.3 km** | Sensitivity calculation allowing a named Article 160-2 endpoint to be the endpoint of a subjourney. It also grants several hypothetical movements. This result depends on the broader Tsurumi interpretation. |
| [Circuit closing at the destination](results/tokyo-terminal.json) | **1,058.0 km** | Hon-Chiba (本千葉) → Soga (蘇我), 2.4 km for fare purposes. This separate sensitivity requires passing the destination once and finishing there on a different section. All other logical stations and all logical sections remain unique. It retains the registered train movements. |

The route files contain both the ordered tariff stations used to test simplicity (`canonical`) and the expanded sequence used to total operating distance (`operating`). These include pass-through stations. The movement records identify where to change trains and which part of the route each permission replaces. All distances in the JSON are integers in tenths of a kilometre.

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

This is a different route between the same ticket endpoints. Its 344 stations are all distinct. The principal stations appear in travel order below. [Full station list](results/tokyo-exclusive.json)

1. Mabashi → Matsudo → Nippori → Tabata → Ikebukuro → Shinjuku → Ochanomizu → Kanda → Akihabara → Kinshichō → Tokyo.
2. Tokyo → Soga via the Keiyō Line → Awa-Kamogawa → Ōami → Narutō → Matsugishi → Narita → Sakura → Chiba → Nishi-Funabashi.
3. Nishi-Funabashi → Minami-Urawa → Akabane → Musashi-Urawa → Nishi-Kokubunji → Tachikawa → Musashi-Kosugi → Shinagawa → Kawasaki → Shitte → Hamakawasaki → Tsurumi → Yokohama.
4. Yokohama → Ōfuna via the Negishi Line → Chigasaki → Hashimoto → Hachiōji → Haijima → Komagawa → Kawagoe → Ōmiya → Takasaki → Shin-Maebashi → Oyama → Tomobe → Abiko → Kita-Kogane.

### Alternative interpretations

The relaxed solution adds a further **14.2 km**. On the way from Shin-Kawasaki it rides to Yokohama and back to Tsurumi under Article 160-2(7), then travels from Tsurumi to Yokohama again. Neither Shin-Kawasaki nor Tsurumi is a ticket endpoint. Whether this particular use on a chosen subjourney qualifies changes the numerical answer. A bound for the relaxed *catalog* applies only to that catalog.

The circuit-closing calculation asks a different question. It requires a second arrival at the destination. The winning Hon-Chiba → Soga ride totals 1,046.4 logical km plus 11.6 km for the Nippori–Tokyo turnback. Article 68(4) addresses where to cut a fare calculation when a circuit closes. Whether Article 157(2) grants the ¥160 fare for this alternative route is still open in this project. The two sensitivity calculations vary separate assumptions. [Articles 67–68](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/02.html) · [Article 157](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/11.html)

## Reproduce

Use Python 3.12 and the [pinned OR-Tools version](requirements.txt). The source cache makes the calculation and route replay independent of live web access. A normal virtual environment can be prepared with the first two commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B src/solve.py --profile registered
python3 -B src/verify.py results/*.json
.venv/bin/python -B -m unittest discover -s tests -v
```

On this machine `.venv` is already populated. A Debian installation without `ensurepip` can instead use `python3 -m venv --without-pip .venv` followed by `pip3 --python .venv install -r requirements.txt`. Pass `--output PATH` to the solver to save a fresh witness and `--workers 1` for a single search worker. Tied routes can differ between runs. A successful solve requires CP-SAT's OPTIMAL status and equality between the independently summed integer objective and the solver's best bound. Replay verifies an individual witness and its stored metadata. Re-solving establishes the optimization bound.

## How the search works

1. Read the [Tokyo boundary inventory](data/tokyo-lines.tsv) against the pinned station catalog. Consecutive station differences in 営業キロ give **748 stations and 779 undirected sections**. Coincident station pairs with equal distance form one section. Disabled rail beyond Kururi is a dead end and cannot shorten any active station pair.
2. Run bounded Dijkstra from every station. Keep all distinct permitted endpoints within 3.0 operating km and omit the JR-ticket exception Kita-Senju–Ayase. The [29 Tokyo fixed-fare pairs](sources/jreast/tokyo-fixed-fares.tsv) all cost more than ¥160.
3. Give each directed train movement a start, end, ordered logical station sequence, mileage sequence and any literal endpoint requirements. The objective sums the lengths of the mileage sequences. A through train uses all its intermediate logical stations even when it has no platform there. A transfer rule can add distance while reserving the corresponding logical route only once.
4. For each eligible ticket pair make an artificial arc from destination back to origin, with zero ridden distance. Exactly one such arc must be used. OR-Tools' single-circuit constraint then selects one connected tour. Removing the artificial arc recovers a single directed open path. Nodes the circuit leaves idle have self-loops. A movement passing through an internal station requires that station's self-loop and consumes its exclusive internal-use capacity.
5. Conversely, adding the corresponding fare arc to any feasible path in the catalog yields a feasible circuit with identical distance. This proves that the optimization covers the declared model. If reversing the route preserves the profile and every movement has a reverse of equal weight and conditions, one orientation per unordered ticket pair suffices. The test suite checks the optimization against an independent exhaustive path enumeration, including asymmetric movements, disjoint cycles, through-station conflicts and endpoint guards.
6. In the circuit-closing sensitivity, use both ticket orientations and a second vertex for the final arrival. Require an earlier visit to the same destination and at most one use of each undirected logical section. Removing the fare arc yields exactly one ride ending at its second visit to that station.

## Evidence needed for an unrestricted Tokyo result

- **Railway coverage.** The station-distance source is a transcription of the October 2025 JR timetable. The area filter uses the December 2026 rule text, including Hakuba, and accounts for the Kururi rail suspension. Check the inventory against an authoritative current passenger-kilometrage table, including the mileage and station identities assigned to passenger trains over connecting tracks. In particular, the Musashino-gō and Shimōsa-gō can run over connections absent as separate lines in the station catalog. The current calculation assigns no new free-standing edge or engineering track length to them. A fare-map junction and a place where passengers can transfer are distinct. [Article 156](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/02.html) · [JR East announcement of the connecting services](https://www.jreast.co.jp/hachioji/info/20100924/20100924_info01.pdf)
- **Extent of alternative-route rights.** Article 160-2 expressly covers Article 157(2) travel. The effect of overlapping a permitted excursion elsewhere on the ride, treating a named station as a subjourney endpoint at Tsurumi, and terminating exactly at circuit closure each need a route-specific primary interpretation. The results above quantify each assumption separately. [Articles 67–68](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/02.html) · [Article 160-2](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html)
- **Qualifying trains.** The Tokyo rows for Article 160-4(2) at Kanda, Yoyogi and Higashi-Kanagawa have modeled patterns. The Shiojiri, Shin-Maebashi and Kuragano rows require a qualifying train with no compulsory supplement. Two sampled Takasaki trains, including Rapid Urban, **stop** at Kuragano. The relaxed run grants the three hypothetical turns, a Shinagawa–Ōsaki mileage convention, and hypothetical through reversals at Ueno. None of those hypothetical moves occurs in its winning witness. This is an audit of the listed possibilities, not a survey of every seasonal train. [Tokyo movements](data/tokyo-movements.tsv) · [Sensitivity cases](data/tokyo-sensitivity.tsv) · [Rapid Urban stopping pattern](sources/timetables/urban.html)
- **Clock time.** JR's 2026–27 announcement covers six specified overnight services, including both directions of the Yamanote Line. Some other lines have only two or three special departures per direction. The user explicitly excluded timetable feasibility from this stage. None of the distance figures certifies a sequence of dated connections. [Six overnight sections](sources/jreast/new-year-2026.tsv) · [JR East announcement, p. 8](https://www.jreast.co.jp/press/2026/20261022_ho.pdf#page=8)

## Repository contents and upkeep

| Path | Purpose |
|---|---|
| [RULES.md](RULES.md) | All 13 fare-exception topics, general conditions, Tokyo area and branch rules. |
| [sources/jreast](sources/jreast/) | Official Japanese browser text extracts with source URLs, current service notice, December overnight services and Tokyo fixed-fare figures. Text extracts omit diagrams. The rulebook links the originals. |
| [sources/timetables](sources/timetables/urls.tsv) | Cached official JR East December 2026 train-stop pages and their URL index. These establish service patterns. |
| [sources/jrcentral/validity.pdf](sources/jrcentral/validity.pdf) | Official JR Central parallel publication of Articles 154–171. [Original](https://railway.jr-central.co.jp/ticket-rule/cjr-regulation/_pdf/000044987.pdf) |
| [sources/jrwest/chapter3.pdf](sources/jrwest/chapter3.pdf) | Official JR West publication of the fares and charges chapter. [Original](https://www.jr-odekake.net/ticket/guide/assets/pdf/stipulation/2026/covenant2-03.pdf) |
| [sources/catalog](sources/catalog/provenance.json) | Pinned Kippu Navi cumulative operating distances, source revision and underlying timetable edition. |
| [data](data/) | Tokyo line boundaries, ordinary/exceptional movement definitions, Article 160-2 Tsurumi approach and exit tables, and sensitivity cases. |
| [src](src/) | Graph and pricing (`tokyo.py`), movement model and optimizer (`search.py`), command line (`solve.py`), and independent route replay (`verify.py`). |
| [tests](tests/test_routes.py) · [results](results/) | Regression tests, brute-force oracle, and five station-level JSON witnesses. |

Cache useful downloaded and generated files inside this repository. Keep scratch files in a local temporary directory and remove them after use. The reusable dependency environment lives in ignored `.venv/`. Update this page and commit completed research or implementation changes to the local Git repository.
