# Farert reference data

The independent comparison uses the 2026 edition of Farert's SQLite station-distance database, dated 17 October 2026. The upstream commit is `f5e5d1009dddb8d82f772e1855b0f6b0c88aa802` and the SHA-256 of the file is `a4aaaa264ddc3192efe35c1352eea91dea03490035e8e8870519f025684474cd`. The copy used for this check stays in the local cache at `sources/farert/jrdbNewest.db`. The upstream terms permit personal study and non-commercial research and restrict redistribution. Git ignores the database. [Original database](https://github.com/farert/farert/blob/f5e5d1009dddb8d82f772e1855b0f6b0c88aa802/db/jrdbNewest.db) · [Terms](https://github.com/farert/farert/blob/f5e5d1009dddb8d82f772e1855b0f6b0c88aa802/db/EULA.txt)

To repeat the comparison in a fresh checkout, run from the repository root.

```sh
curl -fL https://raw.githubusercontent.com/farert/farert/f5e5d1009dddb8d82f772e1855b0f6b0c88aa802/db/jrdbNewest.db -o sources/farert/jrdbNewest.db
python3 -B src/audit_distances.py
```
