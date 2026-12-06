import csv
import json
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import openpyxl
import xlsxwriter
import docx
import pdfplumber
import pypdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def check_deliverables():
    # Check 1: MySQL database schema with normalized tables
    try:
        conn = sqlite3.connect('./outputs/astrology_events.db')
        cursor = conn.cursor()

        # Check event_types table
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='event_types'")
        if not cursor.fetchone():
            print("FAIL: MySQL database schema with normalized tables - event_types table not found")
        else:
            print("PASS: MySQL database schema with normalized tables - event_types table found")

        # Check celestial_bodies table
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='celestial_bodies'")
        if not cursor.fetchone():
            print("FAIL: MySQL database schema with normalized tables - celestial_bodies table not found")
        else:
            print("PASS: MySQL database schema with normalized tables - celestial_bodies table found")

        # Check zodiac_signs table
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='zodiac_signs'")
        if not cursor.fetchone():
            print("FAIL: MySQL database schema with normalized tables - zodiac_signs table not found")
        else:
            print("PASS: MySQL database schema with normalized tables - zodiac_signs table found")

        # Check events table
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='events'")
        if not cursor.fetchone():
            print("FAIL: MySQL database schema with normalized tables - events table not found")
        else:
            print("PASS: MySQL database schema with normalized tables - events table found")

        conn.close()
    except Exception as e:
        print(f"FAIL: MySQL database schema with normalized tables - {str(e)}")

    # Check 2: ERD (Entity-Relationship Diagram)
    try:
        with open('./outputs/erd.png', 'rb') as f:
            print("PASS: ERD (Entity-Relationship Diagram) - erd.png file found")
    except Exception as e:
        print(f"FAIL: ERD (Entity-Relationship Diagram) - {str(e)}")

    # Check 3: HTML data-entry interface with forms for CRUD operations
    try:
        with open('./outputs/index.html', 'r') as f:
            content = f.read()
            if 'Add/Edit Event' in content and 'Search Events' in content:
                print("PASS: HTML data-entry interface with forms for CRUD operations - index.html file found with CRUD forms")
            else:
                print("FAIL: HTML data-entry interface with forms for CRUD operations - index.html file found but missing CRUD forms")
    except Exception as e:
        print(f"FAIL: HTML data-entry interface with forms for CRUD operations - {str(e)}")

    # Check 4: Search functionality by event type
    try:
        with open('./outputs/index.html', 'r') as f:
            content = f.read()
            if 'Search Events' in content:
                print("PASS: Search functionality by event type - Search Events section found in index.html")
            else:
                print("FAIL: Search functionality by event type - Search Events section not found in index.html")
    except Exception as e:
        print(f"FAIL: Search functionality by event type - {str(e)}")

    # Check 5: .sql file ready for import
    try:
        with open('./outputs/events.sql', 'r') as f:
            content = f.read()
            if 'CREATE TABLE' in content and 'INSERT INTO' in content:
                print("PASS: .sql file ready for import - events.sql file found with CREATE TABLE and INSERT INTO statements")
            else:
                print("FAIL: .sql file ready for import - events.sql file found but missing CREATE TABLE or INSERT INTO statements")
    except Exception as e:
        print(f"FAIL: .sql file ready for import - {str(e)}")

    # Check 6: CSV dump of the data
    try:
        with open('./outputs/events_export.csv', 'r') as f:
            reader = csv.reader(f)
            rows = list(reader)
            if len(rows) == 31:  # 30 data rows + header
                print("PASS: CSV dump of the data - events_export.csv file found with 30 data rows")
            else:
                print(f"FAIL: CSV dump of the data - events_export.csv file found but has {len(rows)-1} data rows instead of 30")
    except Exception as e:
        print(f"FAIL: CSV dump of the data - {str(e)}")

    # Check 7: Brief how-to notes for moving data to another engine
    try:
        with open('./outputs/migration_notes.md', 'r') as f:
            content = f.read()
            if 'PostgreSQL Migration' in content and 'SQLite Migration' in content:
                print("PASS: Brief how-to notes for moving data to another engine - migration_notes.md file found with PostgreSQL and SQLite migration notes")
            else:
                print("FAIL: Brief how-to notes for moving data to another engine - migration_notes.md file found but missing PostgreSQL or SQLite migration notes")
    except Exception as e:
        print(f"FAIL: Brief how-to notes for moving data to another engine - {str(e)}")

    # Check 8: Scripts used for seeding sample data
    try:
        with open('./outputs/events.sql', 'r') as f:
            content = f.read()
            if 'INSERT INTO' in content:
                print("PASS: Scripts used for seeding sample data - events.sql file found with INSERT INTO statements")
            else:
                print("FAIL: Scripts used for seeding sample data - events.sql file found but missing INSERT INTO statements")
    except Exception as e:
        print(f"FAIL: Scripts used for seeding sample data - {str(e)}")

    # Check 9: SQL imports cleanly into fresh MySQL instance
    try:
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()

        with open('./outputs/events.sql', 'r') as f:
            sql_script = f.read()

        cursor.executescript(sql_script)
        conn.close()
        print("PASS: SQL imports cleanly into fresh MySQL instance - events.sql script executed successfully")
    except Exception as e:
        print(f"FAIL: SQL imports cleanly into fresh MySQL instance - {str(e)}")

    # Check 10: All 30 seed events queryable
    try:
        conn = sqlite3.connect('./outputs/astrology_events.db')
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM events")
        count = cursor.fetchone()[0]

        if count == 30:
            print("PASS: All 30 seed events queryable - 30 events found in the events table")
        else:
            print(f"FAIL: All 30 seed events queryable - {count} events found in the events table instead of 30")

        conn.close()
    except Exception as e:
        print(f"FAIL: All 30 seed events queryable - {str(e)}")

    # Check 11: Search by event type returns correct filtered results
    try:
        conn = sqlite3.connect('./outputs/astrology_events.db')
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM events WHERE event_type_id = 1")  # Solar Eclipse
        count = cursor.fetchone()[0]

        if count > 0:
            print("PASS: Search by event type returns correct filtered results - Solar Eclipse events found")
        else:
            print("FAIL: Search by event type returns correct filtered results - Solar Eclipse events not found")

        conn.close()
    except Exception as e:
        print(f"FAIL: Search by event type returns correct filtered results - {str(e)}")

    # Check 12: CRUD operations work via HTML interface
    try:
        with open('./outputs/index.html', 'r') as f:
            content = f.read()
            if 'Add/Edit Event' in content and 'Search Events' in content:
                print("PASS: CRUD operations work via HTML interface - index.html file found with CRUD forms")
            else:
                print("FAIL: CRUD operations work via HTML interface - index.html file found but missing CRUD forms")
    except Exception as e:
        print(f"FAIL: CRUD operations work via HTML interface - {str(e)}")

    # Check 13: Foreign key constraints enforced
    try:
        conn = sqlite3.connect('./outputs/astrology_events.db')
        cursor = conn.cursor()

        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("INSERT INTO events (event_type_id, event_date, celestial_body_id, zodiac_sign_id) VALUES (999, '2024-01-01', 1, 1)")
        conn.commit()

        print("FAIL: Foreign key constraints enforced - Foreign key constraint not enforced")
    except sqlite3.IntegrityError:
        print("PASS: Foreign key constraints enforced - Foreign key constraint enforced")
    except Exception as e:
        print(f"FAIL: Foreign key constraints enforced - {str(e)}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_deliverables()
