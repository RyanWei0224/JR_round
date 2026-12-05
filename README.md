# Tokyo 大回り route search

The project asks how many published operating kilometres a passenger can ride in the Tokyo metropolitan area on one minimum-price adult ordinary JR paper ticket. We compute from the tariff, station distances and train movements independently. Timetables and elapsed-time limits are outside the present calculation.

## Research state

The [rulebook](RULES.md) covers all 13 topics in JR East's fare-exception index and the provisions that govern eligibility, exceptions, pricing and validity. It gives the Tokyo-specific lists and the scope of the overnight-service evidence. Research snapshot date: 5 December 2026.

## Repository contents

| Path | Purpose |
|---|---|
| [RULES.md](RULES.md) | Rules, article references and Tokyo movement conditions. |
| [sources/jreast](sources/jreast/) | Japanese browser text extracts of the official guide and tariff, with original URLs in the first line. Diagrams and tables should be checked in the linked originals. |
| [sources/jrcentral/validity.pdf](sources/jrcentral/validity.pdf) | Official JR Central parallel publication of Articles 154–171. [Original PDF](https://railway.jr-central.co.jp/ticket-rule/cjr-regulation/_pdf/000044987.pdf) |
| [sources/jrwest/chapter3.pdf](sources/jrwest/chapter3.pdf) | Official JR West publication of the fares and charges chapter. [Original PDF](https://www.jr-odekake.net/ticket/guide/assets/pdf/stipulation/2026/covenant2-03.pdf) |
| [sources/catalog](sources/catalog/) | Station names and cumulative distance in tenths of a km, from a pinned Kippu Navi data file. The author identifies the October 2025 JR timetable as the source. The JSON contains rail data only. [Provenance](sources/catalog/provenance.json) |
| [data/tokyo-lines.tsv](data/tokyo-lines.tsv) | Article 156 conventional lines and branches, with explicit station boundaries and the Kururi rail suspension applied. |
| [src](src/) | Graph construction and optimization program. |
| [results](results/) | Reproducible calculated routes and their scope. |

## Working conventions

Cache useful downloaded and generated files under this repository. Keep temporary inputs and outputs in a local scratch directory and delete them after use. A reusable dependency environment may live in ignored `.venv/`. Update this page when the rule evidence, model, result or file inventory changes. Commit completed research and implementation milestones to the local Git repository.
