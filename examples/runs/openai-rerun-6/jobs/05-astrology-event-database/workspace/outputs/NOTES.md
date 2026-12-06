# Event Atlas | handover
**30 supplied events · 22 categories.** `events.sql` contains the
MySQL schema, indexes and original records. Open `erd.svg` for the key map.
`events_export.csv` is the joined, human-readable seed export, retaining source
IDs and column order. Use `migration_notes.md` for the other database engines.

## Install on shared hosting
1. Create an empty MySQL database (MySQL 5.7+ with InnoDB). Import `events.sql`
   using phpMyAdmin's Import tab, or `mysql -u USER -p DATABASE < events.sql`.
   The import account needs table/index creation and insert privileges.
2. Serve only `public/` as the web directory, with PHP 7.3+ and PDO MySQL.
   Copy `db-config.example.php` to `db-config.php` one level **above** the served
   files. Set the actual database, user and password; grant the runtime account
   SELECT on all four tables and INSERT/UPDATE/DELETE on events only.
3. Protect the **whole directory including api.php** using the host's HTTPS
   password-protection feature before allowing network access. The application
   is a trusted editor tool: it does not implement users or distinguish readers.
4. Open `search.html` via HTTPS (not file://). Choose a category or date range;
   click a record ID to edit. `index.html` opens a blank form. Unknown times
   display as a dash and sort before midnight on their date; ties sort by ID.
   Results are limited to 50 per page, with indexed chronological traversal.
5. Back up the live database regularly using phpMyAdmin Export or mysqldump.
   Regenerate the MySQL seed snapshot and CSV separately with
   `python3 seed.py path/to/astrology_events.csv fresh-directory`.

## Data conventions
No time zone is supplied; dates and clocks are kept as written. Empty fields
and the CSV sentinel NULL represent missing values, not midnight. Lookup IDs
are local surrogate keys. All twelve signs use conventional elements, modalities
and traditional planetary rulers. Symbols are lookup metadata. Orbital periods
and category descriptions remain NULL because no reference values were provided.

## Acceptance checks
The builder checked a normalized SQLite round trip, every category's ordered
result set, CSV fidelity and rejection of an invalid foreign key. Deployment
checks for the target host:
* `SELECT COUNT(*) FROM events;` should return 30 just after import.
* Filter **Solar Eclipse**: expect 2 seed records.
  Narrow the date range to 2024-04-08 on both sides and check for
  record #1.
* Add a temporary event with a blank time, open its ID, edit the clock to
  midnight, save, verify the change in search, then delete and confirm removal.
* Authentication must cover the API as well as the pages. Check the server log
  if database access fails; configuration and SQL details are not sent to users.
