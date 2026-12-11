# Coverage of the Tokyo maximum

Reviewed on 5 December 2026 and cross-checked against the [VLPI study on December 11](VLPI_AUDIT.md) for one adult ¥160 ordinary paper ticket, with no additional fare or supplement. The objective counts published operating kilometres, including both legs of an authorized turnback. Timetable connections and elapsed time are outside the calculation.

## Counting every maximum route

The count uses the full sequence of published operating-km stations, including intermediate stations passed without stopping. We ran the registered no-supplement model over all 605 fare pairs. The open-path model uses one direction per pair because every registered movement has an equally long, permissible reverse. The destination-circuit model considers both ticket directions and both ways around the circuit. [Enumeration program](src/audit_ties.py) · [Route model](src/search.py)

| Shape searched | Maximum | Tied movement selections | Distinct ridden station sequences | Best distance after excluding every tie |
|---|---:|---:|---:|---:|
| No six-shape, counting a whole-route reversal once | 1,048.1 km | 3 | 1 | 1,047.0 km |
| Circuit required at the destination | 1,058.0 km | 2 | 2 | 1,056.9 km |

Each solve proves an optimum and reconstructs its ordered movements. After each result we require at least one of its selected movement arcs to be absent from the next solution. Every arc for a ridden movement contributes positive distance, so a remaining optimum cannot contain the entire previous selection plus another movement. This excludes one selection at a time, including when two selections give the same station sequence. The first strictly smaller optimum proves that the tied selections are exhausted. Every tied route passes the independent route verifier. [Enumerator and grouping](src/audit_ties.py) · [Replay](src/verify.py)

For **馬橋 → 北小金**, all three selections give the same 1,048.1 km walk. Their only difference is the registered train pairing for the change at 新宿. In the direction from 馬橋, the possibilities are below. The ordinary sections before and after each transfer complete the same 四ツ谷 → 新宿 → 渋谷 station sequence. Individual departures and ordinary train changes along the same sequence are outside this count. [Saved itinerary](results/tokyo-registered.json) · [Transfer definitions](data/tokyo-movements.tsv)

| Arrive at 新宿 on | Leave 新宿 on |
|---|---|
| 中央・総武線各駅停車 | 埼京線 |
| 中央線快速 | 山手線 |
| 中央線快速 | 埼京線 |

For **本千葉 → 蘇我**, the first 849.1 km is identical. From the first arrival at 蘇我, the 208.9 km circuit goes either 蘇我 → 鎌取 → 大網 → 安房鴨川 → 館山 → 木更津 → 蘇我, or through those stations in reverse order. The approach stays in the same direction. The open-path upper bound of 1,048.1 km also rules out an open-path tie at 1,058.0 km. [外房線 first](results/tokyo-six-shape-allowed.json) · [内房線 first](results/tokyo-six-shape-uchibo-first.json)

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

The removal experiment at commit `cedb981` found that excluding the 代々木 transfer via 新宿 reduced the six-shape-off maximum to **1,047.0 km**. Excluding all five non-神田 junctions gave the same value. Both experiments gave **1,058.0 km** with six-shapes allowed. The saved 1,048.1 km route gains 1.4 km from the 新宿 transfer. The saved 1,058.0 km route uses no Article 160-4 junction. Current passenger searches always include the documented free connections. [Default witness](results/tokyo-registered.json) · [Six-shape witness](results/tokyo-six-shape-allowed.json)

The same historical experiment found that omitting the documented 神田 connection alone gave 1,048.1 or 1,058.0 km. The current `--kanda hypothetical` comparison adds a movement to the regular catalog and gives 1,050.7 or 1,060.6 km. The hypothetical movement is reversible and can begin at 御茶ノ水 or 秋葉原. The historical paid example uses just the 神田 permission on Kaiji and reaches 1,049.6 km. Using one real 東京–新宿 Kaiji for both 神田 and 代々木 yields 1,050.7 km on a different underlying route. The paid circuit result is 1,060.6 km. All three figures require the supplement for these Kaiji itineraries. [Hypothetical route](results/tokyo-kanda-hypothetical.json) · [Hypothetical six-shape route](results/tokyo-kanda-hypothetical-six-shape.json) · [Kaiji comparison](src/compare_kaiji.py)

## Applying the overlap rule

We accept the overlapping visits on the 1,048.1 km itinerary. Article 160-2 expressly covers a passenger using Article 157(2), and Article 160-4(2) names the junctions where its qualifying connection applies during that same trip. The underlying route visits each station once. 日暮里–東京 and 代々木–新宿 are separate, prescribed transfers. During the expanded ride, 東京 and 新宿 are each visited twice. The published operator reply on the 北小金–馬橋 example accepts two amendments under internal rules. The rider identifies them as the 日暮里 and 神田 turnbacks at 東京, which overlap even on the 神田–東京 section. This supports counting an independently authorized detour alongside ordinary use of the same station or section. Each detour still needs its own permission. The exact 1,048.1 km itinerary is our application of those provisions. [JR transfer provisions](https://www.jreast.co.jp/ryokaku/02_hen/04_syo/02_setsu/12.html) · [Published reply](https://x.com/lcL4O06tajVKf0O/status/1735217853916406214) · [Cached screenshot](sources/route-reports/dec-2023-1.jpg) · [Firsthand ride](https://jub7le8ep.hatenablog.jp/entry/2023-2024Detourain)

The `exclusive` profile reserves the extra stations for the detour. The earlier 1,035.4 km result missed shorter turnbacks within the authorized 日暮里–東京 section. Adding all interior turn stations gives 1,041.0 km with six-shapes off (1,035.4 + 5.6 via 御徒町) and 1,052.4 km with them allowed. [Six-shape off](results/tokyo-exclusive.json) · [Six-shape allowed](results/tokyo-exclusive-six-shape-allowed.json)

## Independent comparison of stations, distances and fare pairs

Farert's October 2026 database designates 751 stations as members of the same metropolitan area as 東京. Removing 平山, 上総松丘 and 上総亀山 on the suspended 久留里 branch leaves **exactly the same 748 station identities and 779 undirected conventional JR sections** as the project, in both directions of comparison. The audit builds the reference graph from Farert's own station and line tables. It independently enumerates walks of up to 3 km, applies the 北千住–綾瀬 ticket exclusion, and obtains **exactly the same 605 unordered pairs**, compared by identity. [Pinned database and retrieval](sources/farert/SOURCE.md) · [Audit program](src/audit_distances.py) · [Kururi rail service notice](sources/jreast/kururi-status.html)

777 of the 779 section distances also match directly. The two editions put 越谷レイクタウン 0.1 km apart along the 武蔵野線. Farert gives 2.7 and 2.0 km on either side. Saitama Prefecture gives **2.8 km** from 南越谷 to 越谷レイクタウン and **1.9 km** from there to 吉川, the values used here. Both sources total 4.7 km. [Prefecture's original table, p. 1](https://www.pref.saitama.lg.jp/documents/2461/eigyoukiro.pdf#page=1) · [Cached PDF](sources/saitama/eigyoukiro.pdf)

## A train that skips 神田

The published 1,049.6 km and 1,060.6 km rides require a train to pass 神田 to qualify for a change at 東京 on the 御茶ノ水–神田–秋葉原 portion. The documented Kaiji connection requires a supplement. To check the free alternatives, the audit reads the December 2026 line tables, in both directions, for weekdays and holidays, including the New Year columns available on December 11. It checks every 中央線快速 train column calling at 東京 and every 山手線 or 京浜東北線 column calling at both 東京 and 秋葉原. [Twelve source tables](sources/timetables/kanda/urls.tsv) · [JR East Chūō timetable](https://timetables.jreast.co.jp/2612/timetable-v/658u1p.html) · [Audit program](src/audit_kanda.py)

| Line tables | Relevant columns | Columns without a 神田 stop |
|---|---:|---:|
| 中央線快速 | 1,060 | 0 |
| 京浜東北線 | 967 | 0 |
| 山手線 | 1,051 | 0 |
| **Total** | **3,078** | **0** |

A train can appear in more than one day-type table. The figure counts timetable columns. The 上野東京ライン passes 神田 without a supplement and also passes 秋葉原. Its transfer at 上野 is in the solver as a separate movement. An exceptional train published outside the examined tables would require checking its own operating dates, stopping pattern and supplement. [Registered movements](data/tokyo-movements.tsv) · [Kaiji itinerary and sources](sources/route-reports/index.tsv)

## Through trains and connecting tracks

For this timetable-free objective, replace an ordinary through ride between the passenger's actual boarding and alighting points with its assigned passenger tariff path. If that path is already traversable, reserves the same stations and sections, has the same operating km and permits the same joins, the replacement preserves both feasibility and the score. This proves that adding a duplicate through movement cannot raise the optimum. Applying this argument to every pair of consecutive *advertised stops* separately can give the wrong route when the passenger stays aboard. Article 14 defines passenger operating km, while Article 69 specifies cases in which different routes receive a common fare calculation. Paying the same fare is insufficient to establish equal ridden km. [Article 14](https://www.jreast.co.jp/ryokaku/02_hen/01_syo/01_setsu/02.html) · [Article 69](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/03.html)

| Ride | Passenger path represented in the graph | Operating km |
|---|---|---:|
| しもうさ号, 大宮 to 南浦和, staying aboard at 武蔵浦和 | 東北本線 via 浦和 | 7.8 |
| しもうさ号, 大宮 to 武蔵浦和, alighting there | Via 浦和 and 南浦和, then one section of the 武蔵野線 | 9.7 |
| Ordinary 埼京線, 大宮 to 武蔵浦和 | 北与野 → 与野本町 → 南与野 → 中浦和 | 7.4 |
| むさしの号, 大宮 to 北朝霞 | Via 南浦和, 武蔵浦和 and 西浦和 | 16.7 |
| むさしの号, 新小平 to 国立 | Via 西国分寺 | 5.2 |

The fare attribution for the connecting trains comes from a published report of an inquiry to JR East. JR's timetable independently confirms that しもうさ号 calls at 武蔵浦和 between 大宮 and 南浦和. On the reported treatment, splitting that through trip at 武蔵浦和 would incorrectly count 9.7 + 1.9 = 11.6 km. Both the reported paths and the distinct 埼京線 path consist wholly of existing ordinary sections in both directions. No passenger edge or distance bonus is required for these two trains. [JR East しもうさ号 timetable](https://timetables.jreast.co.jp/2612/train/030/032271.html) · [JR East むさしの号 timetable](https://timetables.jreast.co.jp/2612/train/030/034901.html) · [Report of the inquiry](https://wikiwiki.jp/omawari/貨物線を走行する列車の経路) · [Graph check](tests/test_routes.py)

On the ground the しもうさ号 uses the 東北貨物線 on the 大宮–与野 side, then the 武蔵野 connections via 別所信号場 to 武蔵浦和. The 埼京線 takes the separate commuter alignment via 与野本町. Both belong to the 東北本線 family on their respective 大宮 approaches. Article 69 explicitly distinguishes the 東北本線 routes via 与野本町 and via 浦和. The transport ministry records the opening of the 赤羽–大宮 commuter line in 1985. [Firsthand account of the freight route](https://opentp2.blog.fc2.com/blog-entry-1737.html) · [Ministry account of the 埼京線](https://www.mlit.go.jp/hakusyo/transport/shouwa60/ind000502/002.html) · [JR East Article 69](https://www.jreast.co.jp/ryokaku/02_hen/03_syo/01_setsu/03.html)

This removes those ordinary through services as a numerical uncertainty. For a claim covering every free JR service, the remaining relevant cases are genuinely different passenger paths or operating km, and stopping patterns or transfers that grant additional rights such as Article 160-4. The ordinary network and its pricing pairs have already been cross-checked.

## Reproduction

For the hypothetical six-shaped run, the saved witness comes from a single search worker. A three-worker process exited with SIGSEGV before reporting a result. A fresh run with the default four workers and the single-worker run both proved 1,060.6 km.

From the repository root, with the virtual environment described in the [README](README.md) and the local Farert database in place, run the following commands.

```sh
.venv/bin/python -B src/solve.py --no-six-shape
.venv/bin/python -B src/solve.py --allow-six-shape
.venv/bin/python -B src/audit_moves.py
python3 -B src/audit_distances.py
python3 -B src/audit_kanda.py
python3 -B src/verify.py results/*.json
```
