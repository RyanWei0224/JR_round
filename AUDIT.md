# Coverage of the Tokyo maximum

Reviewed on 5 December 2026 for one adult ¥160 ordinary paper ticket, with no additional fare or supplement. The objective counts published operating kilometres, including both legs of an authorized turnback. Timetable connections and elapsed time are outside the calculation.

## Why the former 1,062.3 km result is rejected

| Passage | What the rider does | Distance on the 鶴見–横浜 corridor |
|---|---|---:|
| 1 | Ride the 横須賀線 from 新川崎. Pass 鶴見 and reach 横浜. | 7.1 km south |
| 2 | Change at 横浜 to the 京浜東北線 and ride to 鶴見. | 7.1 km north |
| 3 | Change direction at 鶴見, return to 横浜 and continue to 桜木町. | 7.1 km south |

The distance is 鶴見–新子安 3.1 km, 新子安–東神奈川 2.2 km, and 東神奈川–横浜 1.8 km each way. Both directions can involve several tracks between the same tariff stations. The 1,048.1 km route uses passage 1 and continues from 横浜 to 桜木町. The earlier result used all three, adding 14.2 km. Every profile now rejects passage 3 when it immediately follows passage 2. [Rejected itinerary used in the regression test](tests/fixtures/rejected-tsurumi-1062.3.json) · [Corrected relaxed result](results/tokyo-relaxed.json) · [Default station sequence](results/tokyo-registered.json)

Article 160-2(7) specifies the sides between which a transfer detour via 横浜 can be used. A passenger arriving from the 武蔵中原 side, for example, can go via 横浜 back to 鶴見 to continue towards 国道. Passage 3 of the rejected itinerary introduces a second turnaround, this time at 鶴見. Neither the transfer at 横浜 nor the general metropolitan route-choice clause supplies a permission for that second turn. Article 68(4)(2) normally splits the fare calculation at an ordinary reversal. We exclude that join. Restrictions on reusing the same section elsewhere depend on the particular permissions. [Article 160-2](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [JR East diagrams](https://www.jreast.co.jp/kippu/1106.html) · [Article 68](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/02.html)

## Which assumptions affect the maximum

Each cell is a completed integer optimization with equal objective and upper bound. The first two columns partition all routes eligible when six-shapes are allowed. The same 605 fare pairs enter both classes, with both ticket directions considered when the destination must be visited twice.

| Movements in the optimization | Six-shape off | Circuit required at destination | Best when either is permitted |
|---|---:|---:|---:|
| Registered movements, each reversal authorized | 1,048.1 km | 1,058.0 km | 1,058.0 km |
| Add all seven hypothetical movements and retain registered endpoint requirements | 1,048.1 km | 1,058.0 km | 1,058.0 km |
| Add the same seven, allow literal Article 160-2 endpoints on subjourneys, and require a permission for each reversal | 1,048.1 km | 1,058.0 km | 1,058.0 km |
| Also grant nearest-station transfers at 代々木 and 東神奈川 | 1,048.1 km | 1,058.0 km | 1,058.0 km |
| Also grant a 神田–東京 turnback with no restrictions on train stops | 1,050.7 km | 1,060.6 km | 1,060.6 km |

The second row grants all seven hypotheses together. The third also applies Article 160-2 to subjourney endpoints. All rows check the sections actually ridden on either side of a transfer and exclude an immediate reversal at the join. Reversals inside a permitted movement still count. The seven hypotheses cover the listed 新前橋, 倉賀野 and 塩尻 skipped-junction variants, two 品川–大崎 distance cases, and two through reversals at 上野. Both 1,048.1 and 1,058.0 km have witnesses using only registered movements. [Seven hypotheses](data/tokyo-sensitivity.tsv) · [Optimization audit](src/audit_moves.py)

A further test grants the best possible stop spacing at 代々木 and 東神奈川. It lets the rider board and alight as close as the first station on each branch and then continue anywhere the network allows. The three hypothetical rural junctions already use their first branch stations. Thus all five Tokyo Article 160-4(2) junctions other than 神田 can receive this advantage simultaneously on the ordinary graph, independently of whether any train actually qualifies. Granting those five still gives **1,048.1 km** and **1,058.0 km**. The last row shows the effect of granting the sixth, 神田, even when both trains stop there. Those larger numbers are bounds for that hypothetical catalog. The stopping-pattern check below tests the premise for the free regular services. [JR East's list of junctions](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Optimization audit](src/audit_moves.py)

One interpretation which *does* lower the default result is forbidding the rider to visit an excursion station anywhere else on the trip. This stronger condition gives **1,035.4 km** with six-shapes off and **1,052.4 km** with them allowed. The project applies a named exception to the transfer for which it was granted. This allows the 1,048.1 km itinerary to visit 東京 separately on the 京葉線–総武快速線 transfer. The published two-turnback ride and passenger correspondence support combining prescribed detours and an ordinary visit to 東京 on the same ticket. The correspondence is evidence about the examples the riders submitted. [Six-shape off](results/tokyo-exclusive.json) · [Six-shape allowed under this restriction](results/tokyo-exclusive-six-shape-allowed.json) · [Firsthand ride](https://jub7le8ep.hatenablog.jp/entry/2023-2024Detourain) · [Passenger's report of the JR East response](https://x.com/a_u_beo/status/1729807698433028305)

## Independent comparison of stations, distances and fare pairs

Farert's October 2026 database designates 751 stations as members of the same metropolitan area as 東京. Removing 平山, 上総松丘 and 上総亀山 on the suspended 久留里 branch leaves **exactly the same 748 station identities and 779 undirected conventional JR sections** as the project, in both directions of comparison. The audit builds the reference graph from Farert's own station and line tables. It independently enumerates walks of up to 3 km, applies the 北千住–綾瀬 ticket exclusion, and obtains **exactly the same 605 unordered pairs**, compared by identity. [Pinned database and retrieval](sources/farert/SOURCE.md) · [Audit program](src/audit_distances.py) · [Kururi rail service notice](sources/jreast/kururi-status.html)

777 of the 779 section distances also match directly. The two editions put 越谷レイクタウン 0.1 km apart along the 武蔵野線. Farert gives 2.7 and 2.0 km on either side. Saitama Prefecture gives **2.8 km** from 南越谷 to 越谷レイクタウン and **1.9 km** from there to 吉川, the values used here. Both sources total 4.7 km. [Prefecture's original table, p. 1](https://www.pref.saitama.lg.jp/documents/2461/eigyoukiro.pdf#page=1) · [Cached PDF](sources/saitama/eigyoukiro.pdf)

## A train that skips 神田

The published 1,049.6 km and 1,060.6 km rides require a train to pass 神田 to qualify for a change at 東京 on the 御茶ノ水–神田–秋葉原 portion. The documented Kaiji connection requires a supplement. To check the free alternatives, the audit reads the December 2026 line tables, in both directions, for weekdays and holidays. It checks every 中央線快速 train column calling at 東京 and every 山手線 or 京浜東北線 column calling at both 東京 and 秋葉原. [Twelve source tables](sources/timetables/kanda/urls.tsv) · [JR East Chūō timetable](https://timetables.jreast.co.jp/2612/timetable-v/658u1p.html) · [Audit program](src/audit_kanda.py)

| Line tables | Relevant columns | Columns without a 神田 stop |
|---|---:|---:|
| 中央線快速 | 1,060 | 0 |
| 京浜東北線 | 942 | 0 |
| 山手線 | 1,006 | 0 |
| **Total** | **3,008** | **0** |

A train can appear in more than one day-type table. The figure counts timetable columns. The 上野東京ライン passes 神田 without a supplement and also passes 秋葉原. Its transfer at 上野 is in the solver as a separate movement. An exceptional train published outside the examined tables would require checking its own operating dates, stopping pattern and supplement. [Registered movements](data/tokyo-movements.tsv) · [Kaiji itinerary and sources](sources/route-reports/index.tsv)

## What would establish the absolute Tokyo result

The ordinary station network and endpoint pairs have been checked independently. To extend the numeric upper bounds to *all JR-permitted rides*, each additional service or combination of permissions must either appear in the search or be covered by a route already represented. For example, if a through service uses the same tariff stations and operating km as a sequence of existing legal moves between the same endpoints, that sequence already supplies its full contribution to the bound. A service with different tariff stations, a different published distance, or a new qualifying skipped-junction connection requires a separate check.

JR East's timetable shows the ordinary しもうさ号 running 大宮 → 武蔵浦和 → 南浦和. A published report of an inquiry to JR East assigns its through ride from 大宮 to 南浦和 to the 東北本線 via 浦和. Under that reading a passenger who stays aboard occupies the existing 大宮–浦和–南浦和 tariff path. Alighting at 武蔵浦和 has different endpoints. The report also gives a 南浦和・浦和 attribution for むさしの号. The operator timetable establishes which trains run and where they stop. We have not located an operator publication assigning both occupied stations and passenger operating km to every such use of a connecting line. We therefore have an exact answer for the documented movement set under each six-shape policy and an outstanding service-coverage question for a JR-wide proof inside the Tokyo area. [JR East しもうさ号 timetable](https://timetables.jreast.co.jp/2612/train/030/032271.html) · [JR East むさしの号 timetable](https://timetables.jreast.co.jp/2612/train/030/034901.html) · [Report of the inquiry](https://wikiwiki.jp/omawari/貨物線を走行する列車の経路) · [JR East definitions of operating km](https://www.jreast.co.jp/ryokaku/02_hen/01_syo/01_setsu/02.html)

## Reproduction

From the repository root, with the virtual environment described in the [README](README.md) and the local Farert database in place, run the following commands.

```sh
.venv/bin/python -B src/solve.py --no-six-shape
.venv/bin/python -B src/solve.py --allow-six-shape
.venv/bin/python -B src/audit_moves.py
python3 -B src/audit_distances.py
python3 -B src/audit_kanda.py
python3 -B src/verify.py results/*.json
```
