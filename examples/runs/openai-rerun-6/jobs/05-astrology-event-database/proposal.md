## Understanding
You need a portable MySQL database for eclipses, planetary ingresses, and retrogrades, with a lightweight interface to add, edit, delete, and filter events by type. Results will appear in chronological order.

## Approach
- Use separate event and event-type tables, with foreign keys and a composite index for type-filtered chronological queries.
- Build plain HTML forms with a small PHP/PDO backend for validation and database access. No heavy frameworks.
- Inspect the seed CSV for date and time formats, missing event types, and all 30 expected records.
- Verify the SQL import, editing workflow, and search results in MySQL, and check that filtered searches use the intended index.

## Deliverables
Normalized schema and ER diagram; data-entry and search pages; import-ready `.sql` file; CSV export; seed scripts; and brief instructions for migrating to another database engine.

## Timeline
Estimated effort: **18 hours**, with scheduling dependent on CSV and hosting access.

## Price
**₹25,000 fixed**

## Questions for the client
- Does your shared host support PHP with PDO MySQL, and is there an existing login or hosting-level protection for the editing pages?
- What time zone should events use, and should a blank time mean “unknown” or “all day”?
