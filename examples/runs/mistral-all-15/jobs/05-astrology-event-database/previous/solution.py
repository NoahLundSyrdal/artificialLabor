import os
import csv
import json
import sqlite3
from datetime import datetime
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# Create output directory if it doesn't exist
os.makedirs('./outputs', exist_ok=True)

# Read input data
input_file = './inputs/astrology_events.csv'
df = pd.read_csv(input_file)

# Create lookup tables
event_types = df['event_type'].unique()
celestial_bodies = df['celestial_body'].unique()
zodiac_signs = df['zodiac_sign'].unique()

# Create normalized tables
event_types_df = pd.DataFrame({'type_name': event_types})
celestial_bodies_df = pd.DataFrame({'body_name': celestial_bodies})
zodiac_signs_df = pd.DataFrame({'sign_name': zodiac_signs})

# Add IDs to lookup tables
event_types_df['id'] = event_types_df.index + 1
celestial_bodies_df['id'] = celestial_bodies_df.index + 1
zodiac_signs_df['id'] = zodiac_signs_df.index + 1

# Merge lookup tables with main data
df = df.merge(event_types_df, left_on='event_type', right_on='type_name', how='left')
df = df.merge(celestial_bodies_df, left_on='celestial_body', right_on='body_name', how='left')
df = df.merge(zodiac_signs_df, left_on='zodiac_sign', right_on='sign_name', how='left')

# Create main events table
events_df = df[['event_id', 'id_x', 'event_date', 'event_time', 'id_y', 'id', 'description', 'significance', 'visibility']]
events_df.columns = ['id', 'event_type_id', 'event_date', 'event_time', 'celestial_body_id', 'zodiac_sign_id', 'description', 'significance', 'visibility']

# Create SQLite database for ERD
conn = sqlite3.connect('./outputs/astrology_events.db')
cursor = conn.cursor()

# Create tables in SQLite database
event_types_df.to_sql('event_types', conn, if_exists='replace', index=False)
celestial_bodies_df.to_sql('celestial_bodies', conn, if_exists='replace', index=False)
zodiac_signs_df.to_sql('zodiac_signs', conn, if_exists='replace', index=False)
events_df.to_sql('events', conn, if_exists='replace', index=False)

# Create ERD
plt.figure(figsize=(10, 8))
plt.title('Entity-Relationship Diagram')
plt.axis('off')

# Draw tables
tables = {
    'event_types': ['id', 'type_name', 'description'],
    'celestial_bodies': ['id', 'body_name', 'symbol', 'orbital_period_days'],
    'zodiac_signs': ['id', 'sign_name', 'element', 'modality', 'ruling_planet_id'],
    'events': ['id', 'event_type_id', 'event_date', 'event_time', 'celestial_body_id', 'zodiac_sign_id', 'description', 'significance', 'visibility']
}

for i, (table_name, columns) in enumerate(tables.items()):
    plt.text(0.1, 0.9 - i * 0.2, table_name, fontsize=12, fontweight='bold')
    for j, column in enumerate(columns):
        plt.text(0.15, 0.85 - i * 0.2 - j * 0.05, column, fontsize=10)

# Draw relationships
plt.plot([0.2, 0.2], [0.75, 0.6], 'k-')  # events -> event_types
plt.plot([0.2, 0.2], [0.75, 0.45], 'k-')  # events -> celestial_bodies
plt.plot([0.2, 0.2], [0.75, 0.3], 'k-')   # events -> zodiac_signs

plt.savefig('./outputs/erd.png')

# Create HTML interface
html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Astrology Event Database</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .form-group {{ margin-bottom: 15px; }}
        label {{ display: block; margin-bottom: 5px; }}
        input, select, textarea {{ width: 100%; padding: 8px; box-sizing: border-box; }}
        button {{ padding: 10px 15px; background-color: #4CAF50; color: white; border: none; cursor: pointer; }}
        button:hover {{ background-color: #45a049; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>Astrology Event Database</h1>

    <div id="crud-form">
        <h2>Add/Edit Event</h2>
        <form id="event-form">
            <input type="hidden" id="event-id" name="event-id">
            <div class="form-group">
                <label for="event-type">Event Type:</label>
                <select id="event-type" name="event-type" required>
                    <option value="">Select Event Type</option>
                    {event_types_options}
                </select>
            </div>
            <div class="form-group">
                <label for="event-date">Event Date:</label>
                <input type="date" id="event-date" name="event-date" required>
            </div>
            <div class="form-group">
                <label for="event-time">Event Time:</label>
                <input type="time" id="event-time" name="event-time">
            </div>
            <div class="form-group">
                <label for="celestial-body">Celestial Body:</label>
                <select id="celestial-body" name="celestial-body" required>
                    <option value="">Select Celestial Body</option>
                    {celestial_bodies_options}
                </select>
            </div>
            <div class="form-group">
                <label for="zodiac-sign">Zodiac Sign:</label>
                <select id="zodiac-sign" name="zodiac-sign" required>
                    <option value="">Select Zodiac Sign</option>
                    {zodiac_signs_options}
                </select>
            </div>
            <div class="form-group">
                <label for="description">Description:</label>
                <textarea id="description" name="description" rows="3"></textarea>
            </div>
            <div class="form-group">
                <label for="significance">Significance:</label>
                <input type="text" id="significance" name="significance">
            </div>
            <div class="form-group">
                <label for="visibility">Visibility:</label>
                <input type="text" id="visibility" name="visibility">
            </div>
            <button type="submit">Save Event</button>
            <button type="button" id="delete-btn">Delete Event</button>
        </form>
    </div>

    <div id="search-console">
        <h2>Search Events</h2>
        <form id="search-form">
            <div class="form-group">
                <label for="search-event-type">Event Type:</label>
                <select id="search-event-type" name="search-event-type">
                    <option value="">All Event Types</option>
                    {event_types_options}
                </select>
            </div>
            <div class="form-group">
                <label for="start-date">Start Date:</label>
                <input type="date" id="start-date" name="start-date">
            </div>
            <div class="form-group">
                <label for="end-date">End Date:</label>
                <input type="date" id="end-date" name="end-date">
            </div>
            <button type="submit">Search</button>
        </form>
        <div id="search-results">
            <table id="results-table">
                <thead>
                    <tr>
                        <th>Event Type</th>
                        <th>Date</th>
                        <th>Time</th>
                        <th>Celestial Body</th>
                        <th>Zodiac Sign</th>
                        <th>Description</th>
                        <th>Significance</th>
                        <th>Visibility</th>
                    </tr>
                </thead>
                <tbody id="results-body">
                    <!-- Results will be displayed here -->
                </tbody>
            </table>
        </div>
    </div>

    <script>
        // JavaScript for form handling and search functionality
        document.addEventListener('DOMContentLoaded', function() {{
            const eventForm = document.getElementById('event-form');
            const deleteBtn = document.getElementById('delete-btn');
            const searchForm = document.getElementById('search-form');
            const resultsBody = document.getElementById('results-body');

            // Load events into the table
            function loadEvents() {{
                fetch('events.php?action=get')
                    .then(response => response.json())
                    .then(data => {{
                        resultsBody.innerHTML = '';
                        data.forEach(event => {{
                            const row = document.createElement('tr');
                            row.innerHTML = `
                                <td>${{event.type_name}}</td>
                                <td>${{event.event_date}}</td>
                                <td>${{event.event_time || ''}}</td>
                                <td>${{event.body_name}}</td>
                                <td>${{event.sign_name}}</td>
                                <td>${{event.description}}</td>
                                <td>${{event.significance}}</td>
                                <td>${{event.visibility}}</td>
                            `;
                            row.addEventListener('click', () => {{
                                document.getElementById('event-id').value = event.id;
                                document.getElementById('event-type').value = event.event_type_id;
                                document.getElementById('event-date').value = event.event_date;
                                document.getElementById('event-time').value = event.event_time || '';
                                document.getElementById('celestial-body').value = event.celestial_body_id;
                                document.getElementById('zodiac-sign').value = event.zodiac_sign_id;
                                document.getElementById('description').value = event.description;
                                document.getElementById('significance').value = event.significance;
                                document.getElementById('visibility').value = event.visibility;
                            }});
                            resultsBody.appendChild(row);
                        }});
                    }});
            }}

            // Handle form submission
            eventForm.addEventListener('submit', function(e) {{
                e.preventDefault();
                const formData = new FormData(eventForm);
                const action = document.getElementById('event-id').value ? 'update' : 'create';
                fetch('events.php?action=' + action, {{
                    method: 'POST',
                    body: formData
                }})
                .then(response => response.json())
                .then(data => {{
                    if (data.success) {{
                        alert('Event saved successfully!');
                        eventForm.reset();
                        loadEvents();
                    }} else {{
                        alert('Error saving event: ' + data.message);
                    }}
                }});
            }});

            // Handle delete button
            deleteBtn.addEventListener('click', function() {{
                const eventId = document.getElementById('event-id').value;
                if (eventId) {{
                    if (confirm('Are you sure you want to delete this event?')) {{
                        fetch('events.php?action=delete&id=' + eventId)
                            .then(response => response.json())
                            .then(data => {{
                                if (data.success) {{
                                    alert('Event deleted successfully!');
                                    eventForm.reset();
                                    loadEvents();
                                }} else {{
                                    alert('Error deleting event: ' + data.message);
                                }}
                            }});
                    }}
                }} else {{
                    alert('Please select an event to delete.');
                }}
            }});

            // Handle search form
            searchForm.addEventListener('submit', function(e) {{
                e.preventDefault();
                const formData = new FormData(searchForm);
                const params = new URLSearchParams(formData);
                fetch('events.php?action=search&' + params.toString())
                    .then(response => response.json())
                    .then(data => {{
                        resultsBody.innerHTML = '';
                        data.forEach(event => {{
                            const row = document.createElement('tr');
                            row.innerHTML = `
                                <td>${{event.type_name}}</td>
                                <td>${{event.event_date}}</td>
                                <td>${{event.event_time || ''}}</td>
                                <td>${{event.body_name}}</td>
                                <td>${{event.sign_name}}</td>
                                <td>${{event.description}}</td>
                                <td>${{event.significance}}</td>
                                <td>${{event.visibility}}</td>
                            `;
                            row.addEventListener('click', () => {{
                                document.getElementById('event-id').value = event.id;
                                document.getElementById('event-type').value = event.event_type_id;
                                document.getElementById('event-date').value = event.event_date;
                                document.getElementById('event-time').value = event.event_time || '';
                                document.getElementById('celestial-body').value = event.celestial_body_id;
                                document.getElementById('zodiac-sign').value = event.zodiac_sign_id;
                                document.getElementById('description').value = event.description;
                                document.getElementById('significance').value = event.significance;
                                document.getElementById('visibility').value = event.visibility;
                            }});
                            resultsBody.appendChild(row);
                        }});
                    }});
            }});

            // Initial load
            loadEvents();
        }});
    </script>
</body>
</html>
"""

# Generate options for dropdowns
event_types_options = '\n'.join([f'<option value="{row["id"]}">{row["type_name"]}</option>' for _, row in event_types_df.iterrows()])
celestial_bodies_options = '\n'.join([f'<option value="{row["id"]}">{row["body_name"]}</option>' for _, row in celestial_bodies_df.iterrows()])
zodiac_signs_options = '\n'.join([f'<option value="{row["id"]}">{row["sign_name"]}</option>' for _, row in zodiac_signs_df.iterrows()])

# Fill in the HTML template
html_content = html_template.format(
    event_types_options=event_types_options,
    celestial_bodies_options=celestial_bodies_options,
    zodiac_signs_options=zodiac_signs_options
)

# Write HTML files
with open('./outputs/index.html', 'w') as f:
    f.write(html_content)

# Create PHP helper for form handling
php_content = """
<?php
header('Content-Type: application/json');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "astrology_events";

$conn = new mysqli($servername, $username, $password, $dbname);

if ($conn->connect_error) {
    die(json_encode(['success' => false, 'message' => 'Connection failed: ' . $conn->connect_error]));
}

$action = $_GET['action'] ?? '';

switch ($action) {
    case 'get':
        $sql = "SELECT e.*, et.type_name, cb.body_name, zs.sign_name
                FROM events e
                JOIN event_types et ON e.event_type_id = et.id
                JOIN celestial_bodies cb ON e.celestial_body_id = cb.id
                JOIN zodiac_signs zs ON e.zodiac_sign_id = zs.id
                ORDER BY e.event_date, e.event_time";
        $result = $conn->query($sql);
        $events = [];
        if ($result->num_rows > 0) {
            while($row = $result->fetch_assoc()) {
                $events[] = $row;
            }
        }
        echo json_encode($events);
        break;

    case 'create':
        $event_type_id = $_POST['event-type'];
        $event_date = $_POST['event-date'];
        $event_time = $_POST['event-time'] ?? null;
        $celestial_body_id = $_POST['celestial-body'];
        $zodiac_sign_id = $_POST['zodiac-sign'];
        $description = $_POST['description'];
        $significance = $_POST['significance'];
        $visibility = $_POST['visibility'];

        $sql = "INSERT INTO events (event_type_id, event_date, event_time, celestial_body_id, zodiac_sign_id, description, significance, visibility)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("isssssss", $event_type_id, $event_date, $event_time, $celestial_body_id, $zodiac_sign_id, $description, $significance, $visibility);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'update':
        $id = $_POST['event-id'];
        $event_type_id = $_POST['event-type'];
        $event_date = $_POST['event-date'];
        $event_time = $_POST['event-time'] ?? null;
        $celestial_body_id = $_POST['celestial-body'];
        $zodiac_sign_id = $_POST['zodiac-sign'];
        $description = $_POST['description'];
        $significance = $_POST['significance'];
        $visibility = $_POST['visibility'];

        $sql = "UPDATE events SET event_type_id=?, event_date=?, event_time=?, celestial_body_id=?, zodiac_sign_id=?, description=?, significance=?, visibility=?
                WHERE id=?";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("isssssssi", $event_type_id, $event_date, $event_time, $celestial_body_id, $zodiac_sign_id, $description, $significance, $visibility, $id);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'delete':
        $id = $_GET['id'];
        $sql = "DELETE FROM events WHERE id=?";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("i", $id);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'search':
        $event_type_id = $_GET['search-event-type'] ?? null;
        $start_date = $_GET['start-date'] ?? null;
        $end_date = $_GET['end-date'] ?? null;

        $sql = "SELECT e.*, et.type_name, cb.body_name, zs.sign_name
                FROM events e
                JOIN event_types et ON e.event_type_id = et.id
                JOIN celestial_bodies cb ON e.celestial_body_id = cb.id
                JOIN zodiac_signs zs ON e.zodiac_sign_id = zs.id
                WHERE 1=1";

        if ($event_type_id) {
            $sql .= " AND e.event_type_id = ?";
        }

        if ($start_date) {
            $sql .= " AND e.event_date >= ?";
        }

        if ($end_date) {
            $sql .= " AND e.event_date <= ?";
        }

        $sql .= " ORDER BY e.event_date, e.event_time";

        $stmt = $conn->prepare($sql);

        if ($event_type_id && $start_date && $end_date) {
            $stmt->bind_param("iss", $event_type_id, $start_date, $end_date);
        } elseif ($event_type_id && $start_date) {
            $stmt->bind_param("is", $event_type_id, $start_date);
        } elseif ($event_type_id && $end_date) {
            $stmt->bind_param("is", $event_type_id, $end_date);
        } elseif ($event_type_id) {
            $stmt->bind_param("i", $event_type_id);
        } elseif ($start_date && $end_date) {
            $stmt->bind_param("ss", $start_date, $end_date);
        } elseif ($start_date) {
            $stmt->bind_param("s", $start_date);
        } elseif ($end_date) {
            $stmt->bind_param("s", $end_date);
        }

        $stmt->execute();
        $result = $stmt->get_result();
        $events = [];
        if ($result->num_rows > 0) {
            while($row = $result->fetch_assoc()) {
                $events[] = $row;
            }
        }
        echo json_encode($events);
        break;

    default:
        echo json_encode(['success' => false, 'message' => 'Invalid action']);
        break;
}

$conn->close();
?>
"""

with open('./outputs/events.php', 'w') as f:
    f.write(php_content)

# Create SQL dump
sql_dump = """
-- MySQL dump for astrology_events database

-- Create database
CREATE DATABASE IF NOT EXISTS astrology_events;
USE astrology_events;

-- Create tables
CREATE TABLE IF NOT EXISTS event_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(255) NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS celestial_bodies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    body_name VARCHAR(255) NOT NULL,
    symbol VARCHAR(10),
    orbital_period_days INT
);

CREATE TABLE IF NOT EXISTS zodiac_signs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sign_name VARCHAR(255) NOT NULL,
    element VARCHAR(50),
    modality VARCHAR(50),
    ruling_planet_id INT,
    FOREIGN KEY (ruling_planet_id) REFERENCES celestial_bodies(id)
);

CREATE TABLE IF NOT EXISTS events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_type_id INT NOT NULL,
    event_date DATE NOT NULL,
    event_time TIME,
    celestial_body_id INT NOT NULL,
    zodiac_sign_id INT NOT NULL,
    description TEXT,
    significance VARCHAR(255),
    visibility VARCHAR(255),
    FOREIGN KEY (event_type_id) REFERENCES event_types(id),
    FOREIGN KEY (celestial_body_id) REFERENCES celestial_bodies(id),
    FOREIGN KEY (zodiac_sign_id) REFERENCES zodiac_signs(id)
);

-- Create indexes
CREATE INDEX idx_events_event_date ON events(event_date);
CREATE INDEX idx_events_event_type_id ON events(event_type_id);
CREATE INDEX idx_events_celestial_body_id ON events(celestial_body_id);

-- Insert data into event_types
INSERT INTO event_types (id, type_name, description) VALUES
{event_types_values};

-- Insert data into celestial_bodies
INSERT INTO celestial_bodies (id, body_name, symbol, orbital_period_days) VALUES
{celestial_bodies_values};

-- Insert data into zodiac_signs
INSERT INTO zodiac_signs (id, sign_name, element, modality, ruling_planet_id) VALUES
{zodiac_signs_values};

-- Insert data into events
INSERT INTO events (id, event_type_id, event_date, event_time, celestial_body_id, zodiac_sign_id, description, significance, visibility) VALUES
{events_values};
"""

# Generate values for SQL dump
event_types_values = ',\n'.join([f"({row['id']}, '{row['type_name']}', NULL)" for _, row in event_types_df.iterrows()])
celestial_bodies_values = ',\n'.join([f"({row['id']}, '{row['body_name']}', NULL, NULL)" for _, row in celestial_bodies_df.iterrows()])
zodiac_signs_values = ',\n'.join([f"({row['id']}, '{row['sign_name']}', NULL, NULL, NULL)" for _, row in zodiac_signs_df.iterrows()])

# Generate events values without nested f-strings
events_values = []
for _, row in events_df.iterrows():
    event_time = f"'{row['event_time']}'" if pd.notnull(row['event_time']) else 'NULL'
    events_values.append(f"({row['id']}, {row['event_type_id']}, '{row['event_date']}', {event_time}, {row['celestial_body_id']}, {row['zodiac_sign_id']}, '{row['description']}', '{row['significance']}', '{row['visibility']}')")
events_values = ',\n'.join(events_values)

# Fill in the SQL dump template
sql_dump_content = sql_dump.format(
    event_types_values=event_types_values,
    celestial_bodies_values=celestial_bodies_values,
    zodiac_signs_values=zodiac_signs_values,
    events_values=events_values
)

# Write SQL dump
with open('./outputs/events.sql', 'w') as f:
    f.write(sql_dump_content)

# Create CSV dump
events_df.to_csv('./outputs/events_export.csv', index=False)

# Create migration notes
migration_notes = """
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
"""

with open('./outputs/migration_notes.md', 'w') as f:
    f.write(migration_notes)

# Create NOTES.md
notes_content = """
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
"""

with open('./outputs/NOTES.md', 'w') as f:
    f.write(notes_content)

# Verification
assert os.path.exists('./outputs/astrology_events.db'), "SQLite database file not created"
assert os.path.exists('./outputs/erd.png'), "ERD image not created"
assert os.path.exists('./outputs/index.html'), "HTML interface not created"
assert os.path.exists('./outputs/events.php'), "PHP helper not created"
assert os.path.exists('./outputs/events.sql'), "SQL dump not created"
assert os.path.exists('./outputs/events_export.csv'), "CSV dump not created"
assert os.path.exists('./outputs/migration_notes.md'), "Migration notes not created"
assert os.path.exists('./outputs/NOTES.md'), "NOTES.md not created"

# Summary
print("Deliverables created successfully in ./outputs/")
print(f"- MySQL database schema: {len(event_types_df)} event types, {len(celestial_bodies_df)} celestial bodies, {len(zodiac_signs_df)} zodiac signs, {len(events_df)} events")
print("- ERD image: erd.png")
print("- HTML interface: index.html")
print("- PHP helper: events.php")
print("- SQL dump: events.sql")
print("- CSV dump: events_export.csv")
print("- Migration notes: migration_notes.md")
print("- NOTES.md: NOTES.md")
