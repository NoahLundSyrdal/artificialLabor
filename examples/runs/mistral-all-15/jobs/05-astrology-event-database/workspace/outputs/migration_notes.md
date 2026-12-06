
# Migration Notes

## PostgreSQL Migration

1. Install PostgreSQL and create a new database:
   ```bash
   createdb astrology_events
   ```

2. Use `pg_dump` to import the MySQL dump into PostgreSQL:
   ```bash
   pg_dump -U postgres -d astrology_events -f astrology_events.sql
   ```

3. Adjust the SQL dump for PostgreSQL syntax if necessary.

## SQLite Migration

1. Install SQLite and create a new database:
   ```bash
   sqlite3 astrology_events.db
   ```

2. Use the `.read` command to import the SQL dump:
   ```sql
   .read astrology_events.sql
   ```

3. Adjust the SQL dump for SQLite syntax if necessary.
