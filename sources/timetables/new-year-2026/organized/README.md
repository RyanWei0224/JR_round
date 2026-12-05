# December 31 and January 1 stop times

Each gzip-compressed TSV contains the free local, rapid and special rapid trains in one direction of a JR East December holiday timetable. A row is one station call in one JR column. The 56 tables also include stops outside the 1,048.1 km route. The solver projects these calls onto the route after resolving their times. [Line numbers and service names](../../../../data/tokyo-1048-timetable-spans.tsv) · [Coverage by table](coverage.tsv) · [JR table URLs](../urls.tsv)

The December 6 export contains **315,748 station calls**. Both events occur at 290,276 calls. The other calls are 12,704 origins and 12,768 termini. Every applicable event has a time and a source. [Per-table totals](coverage.tsv)

- `service_date` is the JR operating day. `arrival_jst` and `departure_jst` include their civil date in Japan. A December 31 train can arrive after midnight on January 1. A working from December 30 that continues into December 31 is included.
- `table`, `column` and `stop` identify the JR timetable, its zero-based train column and the zero-based stop within it. Different tables can describe the same through working. The train number can change at a timetable boundary.
- Both time fields preserve minute precision. Equal times mean the two published events fall in the same minute. `origin` means boarding starts there and `terminus` means the train ends there. An empty time with an empty source is unreported. Passing a station creates no stop row.
- Each time has its own source. Paths are relative to the parent cache directory. A Yahoo source ending in `#12345` points to the record for that train ID in the named JSON archive. Each record links to the original whole-train page. A source annotated with `[3 stops]` or `[2 stops]` matched a sequence of consecutive timed stops. A pair of Mini Tokyo sources joined by `+` denotes a published continuation linking two tables. [Mini Tokyo source URLs](../mini-tokyo-sources.tsv) · [Dated arrival checks](../station-arrivals.tsv)
- JR supplies the train numbers, stopping pattern and operating dates. Supplementary whole-train data must match a JR station and clock under the same number or a published continuation. Date-specific Yahoo records can also be matched against adjacent JR stops. Across an unnumbered continuation, the matcher requires three consecutive stations and clock minutes in order and a unique pair of times. A two-stop match requires the same service date and train number. The organized export and the solver use the same reconciliation code. [JR train and boarding sources](../boarding-sources.tsv) · [Yahoo whole-train records and board URLs](../yahoo-trains/) · [Additional dated checks](../dated-stop-checks.json.gz)

Run `.venv/bin/python -B src/build_new_year_timetable.py` from the repository root to regenerate all 56 exports and the coverage report offline. The export verifies that timestamps stay in order along each train column.

To inspect しもうさ号 903E at 西船橋 from the repository root, run

```sh
gzip -cd sources/timetables/new-year-2026/organized/708d2.tsv.gz | awk -F '\t' 'NR==1 || ($1=="2026-12-31" && $4=="903E" && $6=="西船橋")'
```
