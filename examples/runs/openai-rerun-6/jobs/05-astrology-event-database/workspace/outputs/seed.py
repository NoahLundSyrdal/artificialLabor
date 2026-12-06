"""Regenerate events.sql and the readable CSV export from the original CSV.
Usage: python3 seed.py source.csv [destination-directory]
"""
import csv
import re
import sys
from datetime import date, time
from pathlib import Path

FIELDS = "event_id event_type event_date event_time celestial_body zodiac_sign description significance visibility".split()
SIGNS = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
RULERS = "Mars Venus Mercury Moon Sun Mercury Venus Mars Jupiter Saturn Saturn Jupiter".split()
SYMBOLS = dict(zip("Sun Moon Mercury Venus Mars Jupiter Saturn Uranus Neptune Pluto".split(), "☉☽☿♀♂♃♄♅♆♇"))

DDL = """
CREATE TABLE event_types (
 id INT PRIMARY KEY AUTO_INCREMENT,
 type_name VARCHAR(100) NOT NULL UNIQUE,
 description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE celestial_bodies (
 id INT PRIMARY KEY AUTO_INCREMENT,
 body_name VARCHAR(100) NOT NULL UNIQUE,
 symbol VARCHAR(8),
 orbital_period_days DECIMAL(12,3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE zodiac_signs (
 id INT PRIMARY KEY AUTO_INCREMENT,
 sign_name VARCHAR(100) NOT NULL UNIQUE,
 element VARCHAR(12),
 modality VARCHAR(12),
 ruling_planet_id INT,
 FOREIGN KEY (ruling_planet_id) REFERENCES celestial_bodies(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE events (
 id INT PRIMARY KEY AUTO_INCREMENT,
 event_type_id INT NOT NULL,
 event_date DATE NOT NULL,
 event_time TIME,
 celestial_body_id INT,
 zodiac_sign_id INT,
 description TEXT,
 significance TEXT,
 visibility TEXT,
 FOREIGN KEY (event_type_id) REFERENCES event_types(id),
 FOREIGN KEY (celestial_body_id) REFERENCES celestial_bodies(id),
 FOREIGN KEY (zodiac_sign_id) REFERENCES zodiac_signs(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_events_chrono ON events(event_date,event_time,id);
CREATE INDEX ix_events_type_chrono ON events(event_type_id,event_date,event_time,id);
CREATE INDEX ix_events_body ON events(celestial_body_id);
CREATE INDEX ix_events_sign ON events(zodiac_sign_id);
"""

def lit(v):
    if v is None: return "NULL"
    if isinstance(v, int): return str(v)
    return "'" + v.replace("'", "''") + "'"

def build(source, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with open(source, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if set(reader.fieldnames or []) != set(FIELDS): raise ValueError("Unexpected CSV header")
        rows = [{k: None if r[k].strip() in ("", "NULL") else r[k] for k in FIELDS} for r in reader]
    for r in rows:
        r["event_id"] = int(r["event_id"])
        if r["event_id"] <= 0 or not r["event_type"]: raise ValueError("Missing type or invalid ID")
        date.fromisoformat(r["event_date"])
        if r["event_time"]: time.fromisoformat(r["event_time"])
    if len({r["event_id"] for r in rows}) != len(rows): raise ValueError("Duplicate event ID")
    def lookup(names):
        return {v:i for i,v in enumerate(dict.fromkeys(n for n in names if n),1)}
    types = lookup(r["event_type"] for r in rows)
    bodies = lookup([r["celestial_body"] for r in rows]+RULERS)
    signs = lookup(SIGNS+[r["zodiac_sign"] for r in rows])
    sql = ["SET NAMES utf8mb4;", "SET @old_mode=@@SESSION.sql_mode;",
           "SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_BACKSLASH_ESCAPES';", DDL, "START TRANSACTION;"]
    def insert(table, cols, values):
        sql.append("INSERT INTO "+table+" ("+",".join(cols.split())+") VALUES ("+",".join(map(lit,values))+");")
    for name,i in types.items(): insert("event_types","id type_name",(i,name))
    for name,i in bodies.items(): insert("celestial_bodies","id body_name symbol",(i,name,SYMBOLS.get(name)))
    for name,i in signs.items():
        j = i-1
        attrs = (["Fire","Earth","Air","Water"][j%4],["Cardinal","Fixed","Mutable"][j%3],bodies[RULERS[j]]) if name in SIGNS else (None,None,None)
        insert("zodiac_signs","id sign_name element modality ruling_planet_id",(i,name,*attrs))
    for r in rows:
        insert("events","id event_type_id event_date event_time celestial_body_id zodiac_sign_id description significance visibility",
               (r["event_id"],types[r["event_type"]],r["event_date"],r["event_time"],bodies.get(r["celestial_body"]),signs.get(r["zodiac_sign"]),r["description"],r["significance"],r["visibility"]))
    sql += ["COMMIT;","SET SESSION sql_mode=@old_mode;"]
    (dest/"events.sql").write_text("\n".join(sql)+"\n",encoding="utf-8")
    with (dest/"events_export.csv").open("w", encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,FIELDS)
        w.writeheader()
        w.writerows(rows)
    return rows

if __name__=="__main__":
    build(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else ".")
