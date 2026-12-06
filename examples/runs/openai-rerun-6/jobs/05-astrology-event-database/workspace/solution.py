#!/usr/bin/env python3
"""Build the astrology event database and shared-hosting interface."""
import csv
import html
import io
import re
import sqlite3
from collections import Counter
from datetime import date, time
from pathlib import Path

OUT = Path("outputs")
SITE = OUT / "public"
SITE.mkdir(parents=True, exist_ok=True)


def write(name, text):
    (OUT / name).write_text(text.strip() + "\n", encoding="utf-8")


# This standalone importer is also delivered with the project.
SEED = r'''"""Regenerate events.sql and the readable CSV export from the original CSV.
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
'''
write("seed.py", SEED)
ns = {"__name__": "seed_module"}
exec(SEED, ns)
rows = ns["build"](Path("inputs/astrology_events.csv"), OUT)

# Produce native import scripts, not instructions relying on incompatible dump tools.
sql = (OUT / "events.sql").read_text(encoding="utf-8")
portable = sql[sql.index("CREATE TABLE"):sql.rindex("SET SESSION")].replace(
    " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;", ";"
).replace("START TRANSACTION;", "BEGIN;")
sqlite_sql = portable.replace("INT PRIMARY KEY AUTO_INCREMENT", "INTEGER PRIMARY KEY")
write("events.sqlite.sql", "PRAGMA foreign_keys=ON;\n" + sqlite_sql)
pg = portable.replace("INT PRIMARY KEY AUTO_INCREMENT", "INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY")
tables = ["event_types", "celestial_bodies", "zodiac_signs", "events"]
sync = "\n".join(
    f"SELECT setval(pg_get_serial_sequence('{t}','id'), COALESCE(MAX(id),1), COUNT(*)>0) FROM {t};"
    for t in tables
)
write("events.pg.sql", pg[:pg.rindex("COMMIT;")] + sync + "\nCOMMIT;")

write("db-config.example.php", """<?php
// Copy as db-config.php one directory ABOVE the public site files.
return [
 'dsn' => 'mysql:host=localhost;dbname=astrology;charset=utf8mb4',
 'user' => 'change_me',
 'password' => 'change_me'
];
""")

write("public/api.php", r'''<?php
declare(strict_types=1);
ini_set('display_errors','0');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
function fail($message,$code=400) {
    http_response_code($code); echo json_encode(['error'=>$message]); exit;
}
function done($value) {
    echo json_encode($value, JSON_THROW_ON_ERROR); exit;
}
function num($s) {
    if (!is_scalar($s) || !preg_match('/^[1-9]\d{0,9}$/D',(string)$s) || (float)$s>2147483647)
        fail('Invalid identifier.');
    return (int)$s;
}
function day($s) {
    if (!is_string($s) || !preg_match('/^([1-9]\d{3})-(\d\d)-(\d\d)$/D',$s,$m)
        || !checkdate((int)$m[2],(int)$m[3],(int)$m[1])) fail('Enter a valid date.');
    return $s;
}
try {
    $c=require dirname(__DIR__).'/db-config.php';
    $db=new PDO($c['dsn'],$c['user'],$c['password'],[
        PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES=>false]);
    $a=$_GET['action']??'';
    if ($_SERVER['REQUEST_METHOD']==='GET') {
        if ($a==='lookups') {
            $out=[];
            foreach (['event_types'=>'type_name','celestial_bodies'=>'body_name','zodiac_signs'=>'sign_name'] as $t=>$col)
                $out[$t]=$db->query("SELECT id,$col AS label FROM $t ORDER BY $col")->fetchAll();
            done($out);
        }
        if ($a==='get') {
            $q=$db->prepare('SELECT * FROM events WHERE id=?');
            $q->execute([num($_GET['id']??'')]);
            $r=$q->fetch(); if (!$r) fail('Event not found.',404); done($r);
        }
        if ($a==='search') {
            $w=[]; $v=[];
            foreach (['type'=>'e.event_type_id =','from'=>'e.event_date >=','to'=>'e.event_date <='] as $k=>$op) {
                if (($_GET[$k]??'')==='') continue;
                $w[]=$op.' ?'; $v[]=$k==='type'?num($_GET[$k]):day($_GET[$k]);
            }
            if (!empty($_GET['from']) && !empty($_GET['to']) && $_GET['from']>$_GET['to']) fail('End date precedes start date.');
            if (isset($_GET['after'])) {
                $id=num($_GET['after']); $d=day($_GET['day']??''); $t=$_GET['clock']??'';
                if ($t==='') {
                    $w[]='(e.event_date>? OR (e.event_date=? AND (e.event_time IS NOT NULL OR e.id>?)))';
                    array_push($v,$d,$d,$id);
                } else {
                    if (!is_string($t)||!preg_match('/^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$/D',$t)) fail('Invalid cursor.');
                    $w[]='(e.event_date>? OR (e.event_date=? AND (e.event_time>? OR (e.event_time=? AND e.id>?))))';
                    array_push($v,$d,$d,$t,$t,$id);
                }
            }
            $q=$db->prepare('SELECT e.id,e.event_date,e.event_time,t.type_name,b.body_name,z.sign_name,e.description,e.significance,e.visibility
                FROM events e JOIN event_types t ON t.id=e.event_type_id
                LEFT JOIN celestial_bodies b ON b.id=e.celestial_body_id LEFT JOIN zodiac_signs z ON z.id=e.zodiac_sign_id '
                .($w?'WHERE '.implode(' AND ',$w):'').' ORDER BY e.event_date,e.event_time,e.id LIMIT 51');
            $q->execute($v); $r=$q->fetchAll(); done(['more'=>count($r)>50,'rows'=>array_slice($r,0,50)]);
        }
        fail('Unknown action.',404);
    }
    if ($_SERVER['REQUEST_METHOD']!=='POST') fail('Method not allowed.',405);
    // Custom header + no CORS permission prevents cross-site form writes.
    if (($_SERVER['HTTP_X_EVENT_EDITOR']??'')!=='1') fail('Editor header required.',403);
    if ($a==='delete') {
        $q=$db->prepare('DELETE FROM events WHERE id=?'); $q->execute([num($_POST['id']??'')]);
        if (!$q->rowCount()) fail('Event already removed.',404); done(['deleted'=>true]);
    }
    if ($a!=='save') fail('Unknown action.',404);
    $fields=['event_type_id','event_date','event_time','celestial_body_id','zodiac_sign_id','description','significance','visibility'];
    $v=[];
    foreach ($fields as $k) {
        $s=$_POST[$k]??'';
        if (!is_string($s)) fail('Invalid field.');
        if ($k==='event_date') $v[]=day($s);
        elseif ($k==='event_type_id') $v[]=num($s);
        elseif ($s==='') $v[]=null;
        elseif (substr($k,-3)==='_id') $v[]=num($s);
        elseif ($k==='event_time') {
            if (!preg_match('/^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$/D',$s)) fail('Invalid time.');
            $v[]=$s;
        } else {
            if (strlen($s)>8000) fail('Note is too long.');
            $v[]=$s;
        }
    }
    if (($_POST['id']??'')==='') {
        $q=$db->prepare('INSERT INTO events ('.implode(',',$fields).') VALUES (?,?,?,?,?,?,?,?)');
        $q->execute($v); done(['id'=>$db->lastInsertId()]);
    }
    $id=num($_POST['id']); $v[]=$id;
    $q=$db->prepare('UPDATE events SET '.implode('=?,',$fields).'=? WHERE id=?');
    $q->execute($v);
    if (!$q->rowCount()) {
        $q=$db->prepare('SELECT id FROM events WHERE id=?'); $q->execute([$id]);
        if (!$q->fetch()) fail('Event no longer exists.',404);
    }
    done(['id'=>$id]);
} catch (Throwable $e) {
    error_log('Event database: '.$e->getMessage());
    fail('Database operation failed. Check configuration and selected values.',500);
}
''')

def page(title, section, body):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Event Atlas</title><link rel="stylesheet" href="style.css"><script src="atlas.js" defer></script></head>
<body><header><strong>☉ &nbsp; Event Atlas</strong><nav><a href="search.html">Chronology</a><a href="index.html">Add event</a></nav></header>
<main><small>OBSERVATION REGISTER &nbsp; / &nbsp; {section}</small><h1>{title}</h1>{body}
<p id="msg" role="status" aria-live="polite">Connecting to database…</p><noscript>Enable JavaScript to use the database.</noscript></main></body></html>"""


write("public/index.html", page("Event editor","01", """
<p>Record an event below, or choose a record in the <a href="search.html">chronology</a> to revise it.</p>
<form id="editor"><fieldset disabled><legend id="mode">New record</legend><input type="hidden" name="id">
<div class="grid"><label>Event type (required)<select required name="event_type_id"></select></label>
<label>Date (required)<input required type="date" min="1000-01-01" max="9999-12-31" name="event_date"></label>
<label>Time · blank if unknown<input type="time" step="1" name="event_time"></label>
<label>Celestial body<select name="celestial_body_id"></select></label>
<label>Zodiac sign<select name="zodiac_sign_id"></select></label></div>
<label>Notes<textarea rows="3" maxlength="2000" name="description"></textarea></label>
<div class="grid"><label>Significance<textarea maxlength="2000" name="significance"></textarea></label>
<label>Visibility<textarea maxlength="2000" name="visibility"></textarea></label></div>
<button>Save event</button> <button type="button" id="del" hidden>Delete record</button></fieldset></form>"""))
write("public/search.html", page("Event chronology","02", """
<p>Filter the register by category or inclusive date range. Select an ID to open the editor.</p>
<form id="filters"><fieldset class="grid"><legend>Search register</legend>
<label>Category<select name="type"></select></label><label>From<input type="date" name="from"></label>
<label>Through<input type="date" name="to"></label></fieldset></form>
<div class="scroll"><table><thead><tr>""" + "".join("<th>"+s+"</th>" for s in
"ID Date Time Category Body Sign Notes Significance Visibility".split()) + """
</tr></thead><tbody id="results"></tbody></table></div><button id="more" hidden>Next 50 →</button>"""))
write("public/style.css", """
:root{font:16px/1.5 system-ui,sans-serif;color:#172f36;background:#f4f3ed}*{box-sizing:border-box}
body{margin:0}header{background:#153c46;color:white;padding:1rem 5vw;display:flex;justify-content:space-between;gap:1rem}
nav a{color:white;margin-left:1rem}main{max-width:1200px;margin:3rem auto;padding:0 4vw}small,legend{font-weight:700;color:#326768}
small{letter-spacing:.12em}h1{font:clamp(2rem,5vw,3.5rem) Georgia,serif;margin:.4rem 0}a{color:#126363}
fieldset,.scroll{background:white;border:1px solid #c7d3cd;border-radius:.55rem;padding:1rem;margin:1rem 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.8rem}label{display:grid;align-content:start;gap:.3rem;margin:.5rem 0;font-size:.9rem;font-weight:600}
input,select,textarea,button{font:inherit;padding:.55rem;border:1px solid #97aaa7;border-radius:.35rem;min-width:0}
textarea{resize:vertical}button{background:#155c60;color:white;cursor:pointer;margin-top:.6rem}button:disabled{opacity:.55}
#del{background:#864244}.scroll{overflow:auto;padding:0}table{border-collapse:collapse;width:100%;font-size:.88rem}
td,th{padding:.65rem;text-align:left;border-bottom:1px solid #dfe5df;vertical-align:top}th{background:#e1ece7}td:nth-child(2){white-space:nowrap}
#msg{font-weight:600;color:#30575a}
""")
write("public/atlas.js", r'''
'use strict';
const el=id=>document.getElementById(id), msg=t=>el('msg').textContent=t;
async function api(query,body){
 const res=await fetch('api.php?'+query,body?{method:'POST',headers:{'X-Event-Editor':'1'},body}:{}),
 data=await res.json(); if(!res.ok) throw Error(data.error||'Request failed');return data;
}
function options(select,rows,first){
 select.replaceChildren(new Option(first,''),...rows.map(r=>new Option(r.label,r.id)));
}
async function start(){
 const l=await api('action=lookups'), f=el('editor');
 if(f){
  const c=f.elements, box=f.querySelector('fieldset');
  options(c.event_type_id,l.event_types,'Select category…');
  options(c.celestial_body_id,l.celestial_bodies,'Not specified');
  options(c.zodiac_sign_id,l.zodiac_signs,'Not specified');
  const id=new URLSearchParams(location.search).get('id');
  if(id!==null){
   const row=await api('action=get&id='+encodeURIComponent(id));
   for(const [k,v] of Object.entries(row)) if(c.namedItem(k)) c.namedItem(k).value=v??'';
   el('del').hidden=false;el('mode').textContent='Record #'+id;
  }
  box.disabled=false;msg(id?'Editing an existing record.':'Ready for a new record.');
  async function send(action){
   const data=new FormData(f);box.disabled=true;
   try{
    const result=await api('action='+action,data);
    if(action==='delete'){location.replace('search.html');return;}
    c.namedItem('id').value=result.id;history.replaceState(null,'','?id='+encodeURIComponent(result.id));
    el('mode').textContent='Record #'+result.id;el('del').hidden=false;msg('Saved record #'+result.id+'.');
   }catch(e){msg(e.message)}finally{box.disabled=false}
  }
  f.onsubmit=e=>{e.preventDefault();send('save')};
  el('del').onclick=()=>{if(confirm('Permanently delete this event?'))send('delete')};
 }else{
  const form=el('filters'),tbody=el('results'),more=el('more');let seq=0,last=null;
  options(form.elements.type,l.event_types,'All categories');
  async function search(next=false){
   const token=++seq,p=new URLSearchParams(new FormData(form));p.set('action','search');
   if(next && last){p.set('after',last.id);p.set('day',last.event_date);p.set('clock',last.event_time??'')}
   more.hidden=true;tbody.replaceChildren();msg('Searching…');
   try{
    const data=await api(p);if(token!==seq)return;
    for(const r of data.rows){
     const tr=tbody.insertRow(),a=document.createElement('a');a.href='index.html?id='+encodeURIComponent(r.id);
     a.textContent='#'+r.id;tr.insertCell().append(a);
     for(const k of ['event_date','event_time','type_name','body_name','sign_name','description','significance','visibility'])
      tr.insertCell().textContent=r[k]??'—';
    }
    last=data.rows[data.rows.length-1];more.hidden=!data.more;
    msg(last?data.rows.length+' record(s) on this page'+(data.more?' · More available.':'.'):'No matching events.');
   }catch(e){if(token===seq)msg(e.message)}
  }
  form.onchange=()=>search();form.onsubmit=e=>{e.preventDefault();search()};more.onclick=()=>search(true);await search();
 }
}
start().catch(e=>msg('Unable to load register: '+e.message));
''')

# Standalone printable vector ERD.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="650" viewBox="0 0 980 650">',
       '<rect width="980" height="650" fill="#f4f3ed"/>',
       '<g font-family="sans-serif" fill="#173e46"><text x="36" y="48" font-size="28">Event Atlas  /  Relational model</text>',
       '<text x="36" y="78">Each connector runs from a parent key (one) to a referencing field (many).</text>']
def entity(x,y,w,name,fields):
    h=48+len(fields)*22
    svg.extend([f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="white" stroke="#82a19a"/>',
                f'<text x="{x+14}" y="{y+27}" font-size="19" font-weight="bold">{name}</text>'])
    for i,field in enumerate(fields):
        svg.append(f'<text x="{x+14}" y="{y+54+i*22}" font-size="15">{html.escape(field)}</text>')
entity(32,100,235,"event_types",["PK   id","UQ   type_name","description"])
entity(32,270,235,"celestial_bodies",["PK   id","UQ   body_name","symbol","orbital_period_days"])
entity(350,428,235,"zodiac_signs",["PK   id","UQ   sign_name","element","modality","FK   ruling_planet_id"])
entity(690,155,255,"events",["PK   id","FK   event_type_id • required","event_date • required","event_time","FK   celestial_body_id","FK   zodiac_sign_id","description","significance","visibility"])
for points in ["267,150 305,150 305,227 690,227","267,320 320,320 320,293 690,293",
               "267,320 290,320 290,566 350,566","585,478 637,478 637,315 690,315"]:
    svg.append(f'<polyline points="{points}" fill="none" stroke="#18807b" stroke-width="2"/>')
svg.append('<text x="36" y="625">PK  primary key     ·     UQ  unique name     ·     FK  foreign key     ·     Optional associations may be NULL.</text></g></svg>')
write("erd.svg","\n".join(svg))

# Verify all normalized records against the independent source projection and
# exercise every type filter, ordering, nullable clock, and FK enforcement.
db=sqlite3.connect(":memory:")
db.executescript((OUT/"events.sqlite.sql").read_text(encoding="utf-8"))
join="""SELECT e.id,t.type_name,e.event_date,e.event_time,b.body_name,z.sign_name,
e.description,e.significance,e.visibility FROM events e JOIN event_types t ON e.event_type_id=t.id
LEFT JOIN celestial_bodies b ON b.id=e.celestial_body_id LEFT JOIN zodiac_signs z ON z.id=e.zodiac_sign_id"""
fields=ns["FIELDS"]
expected=[tuple(r[k] for k in fields) for r in rows]
assert db.execute(join+" ORDER BY e.id").fetchall()==sorted(expected)
for typ in {r["event_type"] for r in rows}:
    assert db.execute(join+" WHERE t.type_name=? ORDER BY e.event_date,e.event_time,e.id",(typ,)).fetchall()==sorted(
        (r for r in expected if r[1]==typ),key=lambda r:(r[2],r[3] or "",r[0]))
assert not db.execute("PRAGMA foreign_key_check").fetchall()
try:
    db.execute("UPDATE events SET event_type_id=-1 WHERE id=?", (rows[0]["event_id"],))
except sqlite3.IntegrityError:
    db.rollback()
else:
    raise AssertionError("Missing event type constraint")
db.close()
with (OUT/"events_export.csv").open(encoding="utf-8",newline="") as f:
    assert list(csv.DictReader(f))==[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows]

write("migration_notes.md", """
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
  In PostgreSQL use `\\copy` (CSV mode) and run the sequence resets from the script;
  in SQLite `.import --csv --skip 1` into staging tables and convert the NULL
  marker using `NULLIF` before inserting into the constrained tables.
  Compare counts per type, IDs, and orphan checks against the source before switching.
* The web helper targets PDO MySQL. Adapting it requires the new PDO driver/DSN,
  engine-specific generated-ID retrieval and matching NULL ordering in search/paging.
""")
counts=Counter(r["event_type"] for r in rows)
write("NOTES.md", f"""
# Event Atlas | handover
**{len(rows)} supplied events · {len(counts)} categories.** `events.sql` contains the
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
* `SELECT COUNT(*) FROM events;` should return {len(rows)} just after import.
* Filter **{rows[0]['event_type']}**: expect {counts[rows[0]['event_type']]} seed records.
  Narrow the date range to {rows[0]['event_date']} on both sides and check for
  record #{rows[0]['event_id']}.
* Add a temporary event with a blank time, open its ID, edit the clock to
  midnight, save, verify the change in search, then delete and confirm removal.
* Authentication must cover the API as well as the pages. Check the server log
  if database access fails; configuration and SQL details are not sent to users.
""")
for name in ("erd.svg","events.sql","events_export.csv","migration_notes.md","seed.py",
             "public/index.html","public/search.html","public/atlas.js","public/api.php","NOTES.md"):
    assert (OUT/name).stat().st_size>0
print(f"Built Event Atlas in {OUT}/: {len(rows)} events, {len(counts)} categories; data checks passed.")
