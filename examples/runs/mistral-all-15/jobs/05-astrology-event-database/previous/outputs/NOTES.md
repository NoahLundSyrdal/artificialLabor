
# Astrology Event Database & Interface

## Deliverables

1. **MySQL Database Schema**:
   - Normalized tables for event_types, celestial_bodies, zodiac_signs, and events.
   - Foreign key constraints and indexes for efficient querying.

2. **Entity-Relationship Diagram (ERD)**:
   - PNG image showing the relationships between tables.

3. **HTML Data-Entry Interface**:
   - `index.html`: Main form for adding, editing, and deleting events.
   - `events.php`: PHP helper for form handling and database operations.

4. **Search Functionality**:
   - Search by event type and date range.

5. **SQL Dump**:
   - `events.sql`: Full DDL and seed data for the database.

6. **CSV Dump**:
   - `events_export.csv`: Data dump of the events table.

7. **Migration Notes**:
   - `migration_notes.md`: Instructions for migrating the database to PostgreSQL and SQLite.

## Assumptions

1. The client expects a simple, lightweight solution without heavy frameworks.
2. The HTML interface should work on basic shared hosting with plain HTML/CSS/vanilla JS.
3. Optional PHP helper is acceptable for form handling.

## How to Use

1. **Database Setup**:
   - Import `events.sql` into a MySQL database.
   - Alternatively, use the CSV dump `events_export.csv` to populate the database.

2. **Web Interface**:
   - Place `index.html` and `events.php` on a web server with PHP support.
   - Access `index.html` in a web browser to use the data-entry interface.

3. **Search Functionality**:
   - Use the search form on `index.html` to filter events by type and date range.

4. **Database Migration**:
   - Follow the instructions in `migration_notes.md` to migrate the database to PostgreSQL or SQLite.
