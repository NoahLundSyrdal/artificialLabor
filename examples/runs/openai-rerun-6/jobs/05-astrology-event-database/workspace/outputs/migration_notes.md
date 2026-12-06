# Moving the register
The three SQL files are **seed snapshots**, not backups of later edits. Import only into
an empty database. IDs, parent rows and nullable fields are carried across intact.

* **PostgreSQL 12+**: create a UTF-8 database, then run
  `psql -v ON_ERROR_STOP=1 -d astrology -f events.pg.sql`. The script uses identity
  columns and resets their sequences after inserting explicit IDs. For matching
  chronology use `ORDER BY event_date,event_time NULLS FIRST,id`. After migration,
  `pg_dump -Fc astrology > astrology.dump` backs up PostgreSQL, not MySQL.
* **SQLite 3**: `sqlite3 -bail astrology.db < events.sqlite.sql`. Enable
  `PRAGMA foreign_keys=ON` on **every connection**. ISO dates and times are stored
  as sortable strings. Inspect with `PRAGMA foreign_key_check;`.
* **Later production data**: take a consistent snapshot of all four MySQL tables.
  Use the target SQL file's DDL only; don't also load its seed rows. Export UTF-8
  CSVs per table with explicit column headers and IDs. Choose an unambiguous NULL
  encoding, configure the loader accordingly, and preserve quoted multiline text.
  Load event_types and celestial_bodies first, then zodiac_signs, then events.
  In PostgreSQL use `\copy` (CSV mode) and run the sequence resets from the script;
  in SQLite `.import --csv --skip 1` into staging tables and convert the NULL
  marker using `NULLIF` before inserting into the constrained tables.
  Compare counts per type, IDs, and orphan checks against the source before switching.
* The web helper targets PDO MySQL. Adapting it requires the new PDO driver/DSN,
  engine-specific generated-ID retrieval and matching NULL ordering in search/paging.
