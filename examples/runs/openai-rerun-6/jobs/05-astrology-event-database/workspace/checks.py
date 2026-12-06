#!/usr/bin/env python3
import csv
import functools
import io
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from contextlib import ExitStack
from pathlib import Path

IN = Path("inputs").resolve()
OUT = Path("outputs").resolve()
FIELDS = "event_id event_type event_date event_time celestial_body zodiac_sign description significance visibility".split()
COLS = {
    "event_types": "id type_name description",
    "celestial_bodies": "id body_name symbol orbital_period_days",
    "zodiac_signs": "id sign_name element modality ruling_planet_id",
    "events": "id event_type_id event_date event_time celestial_body_id zodiac_sign_id description significance visibility",
}
FKS = [
    ("events", "event_type_id", "event_types"),
    ("events", "celestial_body_id", "celestial_bodies"),
    ("events", "zodiac_sign_id", "zodiac_signs"),
    ("zodiac_signs", "ruling_planet_id", "celestial_bodies"),
]
JOIN = """SELECT e.id,t.type_name,e.event_date,e.event_time,b.body_name,z.sign_name,
                 e.description,e.significance,e.visibility
          FROM events e LEFT JOIN event_types t ON t.id=e.event_type_id
          LEFT JOIN celestial_bodies b ON b.id=e.celestial_body_id
          LEFT JOIN zodiac_signs z ON z.id=e.zodiac_sign_id"""
TYPES = set(("Solar Eclipse|Lunar Eclipse|Mercury Retrograde|Mercury Direct|Venus Ingress|"
             "Mars Ingress|Jupiter Ingress|Saturn Retrograde|Venus Retrograde|Venus Direct|"
             "Mars Retrograde|Neptune Retrograde|Pluto Ingress|New Moon|Full Moon|Jupiter Retrograde|"
             "Uranus Retrograde|Spring Equinox|Summer Solstice|Autumn Equinox|Winter Solstice|Saturn Direct").split("|"))
stack = ExitStack()
failed = 0


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def check(name, fn):
    global failed
    try:
        msg = fn()
        status = "PASS"
    except Exception as e:
        failed += 1
        status, msg = "FAIL", str(e) or type(e).__name__
    print(f"{status}: {name} - {' '.join(str(msg).split())[:650]}", flush=True)


def once(fn):
    # Cache setup failures as well as successes.
    @functools.lru_cache(None)
    def attempt():
        try:
            return True, fn()
        except Exception as e:
            return False, str(e)
    @functools.wraps(fn)
    def get():
        ok, val = attempt()
        need(ok, val)
        return val
    return get


@once
def temp():
    return Path(stack.enter_context(tempfile.TemporaryDirectory()))


def text(rel):
    return (OUT / rel).read_text(encoding="utf-8-sig")


def canon(row):
    need(len(row) == 9, f"expected nine fields: {row!r}")
    return tuple(None if v is None or (i in (3, 4, 5) and v in ("", "NULL"))
                 else str(v) for i, v in enumerate(row))


def readcsv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, strict=True)
        need(len(r.fieldnames or []) == 9 and set(r.fieldnames) == set(FIELDS),
             f"incorrect header {r.fieldnames}")
        data = []
        for row in r:
            need(None not in row and None not in row.values(), f"ragged row {r.line_num}")
            data.append(canon([row[k] for k in FIELDS]))
        return data


@once
def source():
    rows = readcsv(IN / "astrology_events.csv")
    need(len(rows) == len({r[0] for r in rows}) == 30, "source must have 30 distinct IDs")
    need({r[1] for r in rows} == TYPES, "source categories differ from brief")
    return rows


def compare(rows):
    actual = sorted(map(tuple, rows), key=lambda r: int(r[0]))
    exp = sorted(source(), key=lambda r: int(r[0]))
    need(len(actual) == len(exp), f"{len(actual)} rows instead of {len(exp)}")
    for a, b in zip(actual, exp):
        for k, x, y in zip(FIELDS, a, b):
            need(x == y, f"source ID {b[0]}, {k}: expected {y!r}, got {x!r}")
    return "30 unique IDs, all 270 field values match the client CSV (unknown times distinct from midnight)"


def erd():
    root = ET.fromstring(text("erd.svg"))
    need(root.tag.split("}")[-1] == "svg", "not SVG")
    labels = " ".join(root.itertext()).lower()
    for t in COLS:
        need(t in labels, f"missing entity {t}")
    for _, c, _ in FKS[:3]:
        need(c in labels, f"missing relationship label {c}")
    lines = sum(e.tag.split("}")[-1] in ("path", "line", "polyline") for e in root.iter())
    need(lines >= 3, "no identifiable relationship connectors")
    return f"parseable SVG with four named entities, event FK labels and {lines} connector/line elements"


def notes():
    s = text("migration_notes.md").lower()
    for pat in (r"postgres", r"psql\b", r"sqlite3\b", r"events\.pg\.sql",
                r"events\.sqlite\.sql", r"foreign_keys", r"null", r"csv"):
        need(re.search(pat, s), f"missing migration guidance matching {pat}")
    for file in ("events.pg.sql", "events.sqlite.sql"):
        need("CREATE TABLE" in text(file).upper(), f"missing target schema in {file}")
    return "PostgreSQL and SQLite commands, referenced snapshots, NULL/CSV and integrity guidance present"


def sqlite_snapshot():
    with sqlite3.connect(":memory:") as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(text("events.sqlite.sql"))
        need(not db.execute("PRAGMA foreign_key_check").fetchall(), "SQLite orphan rows")
        return compare([tuple(str(v) if v is not None else None for v in r) for r in db.execute(JOIN)])


def ddl():
    s = text("events.sql")
    for t, cols in COLS.items():
        m = re.search(r"\bCREATE\s+TABLE\s+`?" + t + r"`?\s*\((.*?)\)\s*(?:ENGINE\b|;)", s, re.I | re.S)
        need(m, f"missing table {t}")
        body = m[1].replace("`", "")
        for c in cols.split():
            need(re.search(r"(?:^|,)\s*" + c + r"\s+\w+", body, re.I), f"missing {t}.{c}")
        need(re.search(r"\bid\s+\w+[^,]*PRIMARY\s+KEY|PRIMARY\s+KEY\s*\(\s*id\s*\)", body, re.I),
             f"missing {t} ID primary key")
        for owner, c, target in FKS:
            if owner == t:
                pat = rf"FOREIGN\s+KEY\s*\(\s*{c}\s*\)\s*REFERENCES\s+{target}\s*\(\s*id\s*\)"
                need(re.search(pat, body, re.I), f"missing relationship {owner}.{c} -> {target}")
    for c in ("event_date", "event_type_id", "celestial_body_id"):
        need(re.search(rf"\bON\s+`?events`?\s*\(\s*`?{c}`?\s*[,)]", s, re.I),
             f"missing leading index on events.{c}")
    return "all specified columns, four ID primary keys, four foreign keys and three required leading index columns in MySQL DDL"


def run(args, **kwargs):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=kwargs.pop("timeout", 30), **kwargs)
    need(p.returncode == 0, f"{Path(args[0]).name}: {p.stderr.decode(errors='replace')[-1200:]}")
    return p.stdout.decode("utf-8")


def seed():
    d = temp() / "regen"
    d.mkdir()
    run([sys.executable, "-IB", str(OUT / "seed.py"), str(IN / "astrology_events.csv"), str(d)], cwd=d)
    compare(readcsv(d / "events_export.csv"))
    need((d / "events.sql").read_text("utf-8-sig").strip() == text("events.sql").strip(),
         "regenerated SQL differs from delivered seed snapshot")
    return "seed.py regenerated matching MySQL snapshot and source-equivalent CSV in scratch directory"


def lightweight():
    s = "\n".join(text("public/" + n) for n in ("index.html", "search.html", "atlas.js", "style.css"))
    need(not re.search(r"""(?:src|href)\s*=\s*['"](?:https?:)?//|react-dom|angular\.module|new Vue\(""", s, re.I),
         "external page dependency or framework detected")
    for n in ("index.html", "search.html"):
        page = text("public/" + n)
        need(re.search(r"<!doctype\s+html", page, re.I), f"{n} not plain HTML")
        for ref in re.findall(r'(?:src|href)="([^"#?]+)"', page):
            need((OUT / "public" / ref).is_file(), f"unresolved page asset {ref}")
    need("PDO" in text("public/api.php") and "mysql:" in text("db-config.example.php"), "missing MySQL/PHP wiring")
    return "two standalone HTML pages, local assets, vanilla client and configurable PHP/PDO helper"


def tool(*names):
    for name in names:
        if shutil.which(name):
            return shutil.which(name)
    raise RuntimeError("runtime unavailable: " + " or ".join(names))


def launch(args):
    log = stack.enter_context(tempfile.TemporaryFile())
    p = subprocess.Popen(args, stdout=log, stderr=log, cwd=temp())
    def stop():
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    stack.callback(stop)
    return p, log


def wait(fn, seconds=8, proc=None):
    deadline = time.monotonic() + seconds
    last = "condition false"
    while time.monotonic() < deadline:
        if proc and proc[0].poll() is not None:
            proc[1].seek(0)
            raise RuntimeError("service exited: " + proc[1].read().decode(errors="replace")[-900:])
        try:
            val = fn()
            if val:
                return val
        except Exception as e:
            last = str(e)
        time.sleep(.1)
    raise RuntimeError("timed out: " + last)


@once
def mysql():
    server, client = tool("mysqld"), tool("mysql")
    version = run([server, "--version"]).strip()
    need("mariadb" not in version.lower(), "MySQL server required for native import check, found MariaDB")
    d = temp()
    sock = d / "mysql.sock"
    base = [server, "--no-defaults", "--datadir=" + str(d / "data")]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        base.append("--user=root")
    run(base + ["--initialize-insecure"], timeout=120)
    proc = launch(base + ["--socket=" + str(sock), "--skip-networking",
                          "--pid-file=" + str(d / "mysql.pid")])
    cmd = [client, "--no-defaults", "--protocol=SOCKET", "--socket=" + str(sock), "-uroot",
           "--default-character-set=utf8mb4", "--batch", "--raw", "--skip-column-names"]
    wait(lambda: run(cmd + ["-e", "SELECT 1"]).strip() == "1", 30, proc)
    run(cmd + ["-e", "CREATE DATABASE acceptance CHARACTER SET utf8mb4"])
    cmd.append("acceptance")
    run(cmd, input=(OUT / "events.sql").read_bytes())
    return cmd, sock, version


def query(sql):
    return run(mysql()[0] + ["-e", sql]).rstrip("\n")


def native_rows():
    cols = JOIN.split("SELECT ", 1)[1].split("FROM ", 1)[0].strip()
    sql = "SELECT JSON_ARRAY(" + cols + ") FROM " + JOIN.split("FROM ", 1)[1]
    return compare([tuple(None if v is None else str(v) for v in json.loads(line))
                    for line in query(sql).splitlines()])


def lookups():
    vals = query("SELECT type_name FROM event_types").splitlines()
    need(len(vals) == 22 and set(vals) == TYPES, f"unexpected lookup contents ({len(vals)} rows)")
    return "exactly the 22 requested distinct seed categories"


def fk():
    for owner, col, target in FKS:
        bad = int(query(f"SELECT COALESCE(MAX(id),0)+1 FROM {target}"))
        p = subprocess.run(mysql()[0] + ["-e", f"START TRANSACTION; UPDATE {owner} SET {col}={bad} LIMIT 1; ROLLBACK"],
                           capture_output=True, timeout=10)
        need(p.returncode and b"1452" in p.stderr, f"{owner}.{col} did not reject absent parent with MySQL error 1452")
    return "all four invalid parent assignments rejected in disposable transactions"


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http(url, method="GET", payload=None):
    req = urllib.request.Request(url, method=method,
                                 data=None if payload is None else json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.load(r)


@once
def site():
    _, sock, _ = mysql()
    php = tool("php")
    d = temp() / "site"
    shutil.copytree(OUT / "public", d / "public")
    (d / "db-config.php").write_text(
        "<?php return ['dsn'=>'mysql:unix_socket=" + str(sock) +
        ";dbname=acceptance;charset=utf8mb4','user'=>'root','password'=>''];", encoding="utf-8")
    host = f"127.0.0.1:{port()}"
    proc = launch([php, "-S", host, "-t", str(d / "public")])
    url = "http://" + host + "/"
    wait(lambda: http(url + "api.php?action=lookups").get("event_types"), proc=proc)
    return url


@once
def driver():
    exe = tool("chromedriver")
    binary = tool("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")
    n = port()
    base = f"http://127.0.0.1:{n}"
    proc = launch([exe, f"--port={n}"])
    wait(lambda: http(base + "/status")["value"]["ready"], proc=proc)
    caps = {"browserName": "chrome", "goog:chromeOptions": {
        "binary": binary, "args": ["--headless", "--no-sandbox", "--disable-dev-shm-usage",
                                   "--user-data-dir=" + str(temp() / "chrome")]}}
    sid = http(base + "/session", "POST", {"capabilities": {"alwaysMatch": caps}})["value"]["sessionId"]
    return base + "/session/" + sid


def js(script, *args):
    return http(driver() + "/execute/sync", "POST", {"script": script, "args": args})["value"]


def page(path):
    url = site() + path
    http(driver() + "/url", "POST", {"url": url})


def inputs(values):
    js("""for(const [name,v] of Object.entries(arguments[0])){
      const e=document.querySelector('[name="'+name+'"]'); e.value=v;
      e.dispatchEvent(new Event('input',{bubbles:true}));
      e.dispatchEvent(new Event('change',{bubbles:true}));}""", values)


def results():
    return js("return [...document.querySelectorAll('#results tr')].map(r=>r.cells[0]?.textContent.trim()).filter(x=>/^\\d+$/.test(x))")


def search_setup():
    page("search.html")
    wait(lambda: js("return document.querySelector('select[name=type]').options.length>1"))
    return js("return Object.fromEntries([...document.querySelector('[name=type]').options].map(o=>[o.text,o.value]))")


def ids(rows):
    return [r[0] for r in sorted(rows, key=lambda r: (r[2], r[3] or "", int(r[0])))]


def search():
    opts = search_setup()
    rows = source()
    wait(lambda: results() == ids(rows))
    worst = 0
    for typ in sorted(TYPES):
        need(typ in opts, f"missing filter option {typ}")
        t = time.monotonic()
        inputs({"type": opts[typ]})
        expected = ids(r for r in rows if r[1] == typ)
        wait(lambda: results() == expected)
        worst = max(worst, time.monotonic() - t)
    return f"all 30 IDs in chronology and exact ordered IDs for 22 categories; slowest local browser filter {worst:.2f}s (not a shared-host benchmark)"


def ranges():
    opts = search_setup()
    rows = source()
    typ = "Solar Eclipse"
    for r in [r for r in rows if r[1] == typ]:
        # Change one boundary at a time; let requests settle between states.
        page("search.html")
        wait(lambda: results() == ids(rows))
        picked = [x for x in rows if x[1] == typ]
        inputs({"type": opts[typ]})
        wait(lambda: results() == ids(picked))
        inputs({"from": r[2]})
        wait(lambda: results() == ids(x for x in picked if x[2] >= r[2]))
        inputs({"to": r[2]})
        wait(lambda: results() == [r[0]])
    return "combined type/from/through filters retain exactly the matching IDs on inclusive date boundaries"


def crud():
    page("index.html")
    wait(lambda: js("return !document.querySelector('#editor fieldset').disabled"))
    js("""for(const name of ['event_type_id','celestial_body_id','zodiac_sign_id']){
      const e=document.querySelector('[name='+name+']'); if(e.options.length<2)throw Error(name);
      e.selectedIndex=1;}""")
    inputs({"event_date": "2031-09-08", "event_time": "09:31:15", "description": "Acceptance observation"})
    js("document.querySelector('#editor button').click()")
    eid = wait(lambda: js("return document.querySelector('[name=id]').value"))
    need(re.fullmatch(r"\d+", eid) and eid not in {r[0] for r in source()}, f"unexpected new ID {eid}")
    where = " FROM events WHERE id=" + eid
    need(query("SELECT event_date,event_time,description" + where) ==
         "2031-09-08\t09:31:15\tAcceptance observation", "create did not persist form data")
    page("index.html?id=" + eid)
    wait(lambda: js("return document.querySelector('[name=description]').value") == "Acceptance observation")
    inputs({"event_time": "", "description": "Edited observation"})
    js("document.querySelector('#editor button').click()")
    wait(lambda: query("SELECT description,event_time IS NULL" + where) == "Edited observation\t1")
    js("window.confirm=()=>true;document.querySelector('#del').click()")
    wait(lambda: query("SELECT COUNT(*)" + where) == "0")
    native_rows()
    return f"created ID {eid}, reopened persisted values, changed notes and cleared time, deleted via editor; original 30 rows intact"


def performance():
    # The client specifies neither an SLA nor a load profile. Time bounded
    # requests against the real PHP helper, not SQL text or a mock database.
    from urllib.parse import urlencode
    url = site() + "api.php?"
    cats = http(url + "action=lookups")["event_types"]
    worst = 0
    for cat in cats:
        t = time.monotonic()
        reply = http(url + urlencode({"action": "search", "type": cat["id"]}))
        duration = time.monotonic() - t
        rows = reply if isinstance(reply, list) else next(
            (v for v in reply.values() if isinstance(v, list)), None)
        need(isinstance(rows, list), "search response lacks rows")
        expected = ids(r for r in source() if r[1] == cat["label"])
        need([str(r["id"]) for r in rows] == expected, f"wrong ordered results for {cat['label']}")
        worst = max(worst, duration)
    need(len(cats) == 22, "not all categories exercised")
    return f"22 correct bounded searches on seed dataset via local PHP/MySQL; max {worst:.3f}s, HTTP timeout 12s; actual host speed unmeasured"


if __name__ == "__main__":
    try:
        for name, fn in [
            ("Normalized MySQL schema, keys and indexes", ddl),
            ("Entity-relationship diagram", erd),
            ("CSV dump fidelity and format", lambda: compare(readcsv(OUT / "events_export.csv"))),
            ("Reproducible sample-data seed script", seed),
            ("PostgreSQL and SQLite migration instructions", notes),
            ("SQLite migration snapshot preserves source events", sqlite_snapshot),
            ("Plain HTML and shared-host-compatible assets", lightweight),
            ("Import-ready SQL in fresh native MySQL", lambda: "import completed: " + mysql()[2]),
            ("All MySQL seed events queryable with correct values", native_rows),
            ("Seed category lookup", lookups),
            ("Foreign key constraints enforced", fk),
            ("Bounded search response on a local shared-host stack equivalent", performance),
            ("HTML category dropdown and chronological results", search),
            ("Inclusive date range and category intersection", ranges),
            ("Connected HTML create, read, edit and delete", crud),
        ]:
            check(name, fn)
    finally:
        stack.close()
    sys.exit(int(bool(failed)))
