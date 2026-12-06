from pathlib import Path
from collections import Counter, defaultdict
from datetime import date, datetime
import math
import re
import unicodedata
import warnings

import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.utils.datetime import from_excel
from openpyxl.worksheet.cell_range import MultiCellRange

warnings.filterwarnings("ignore", category=UserWarning)

def check(title, fn):
    try:
        ok, evidence = fn()
    except Exception as exc:
        ok, evidence = False, f"{type(exc).__name__}: {exc}"
    print(f"{'PASS' if ok else 'FAIL'}: {title} - {' '.join(str(evidence).split())[:650]}")

def need(test, msg):
    if not test:
        raise ValueError(msg)

def norm(x):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", str(x or "")).casefold()))

def text(x):
    return "" if x is None else str(x).strip()

def files(directory):
    return sorted(p for p in Path(directory).rglob("*") if p.is_file() and not p.name.startswith("~$"))

def excel(p):
    return p.suffix.lower() in {".xlsx", ".xlsm"}

def outpath():
    fs = files("./outputs")
    books = [p for p in fs if excel(p)]
    need(len(books) == 1, f"found {len(books)} Excel workbooks among {len(fs)} output files")
    return books[0]

cache = {}
def book(p, values=False):
    key = (p, values)
    if key not in cache:
        cache[key] = openpyxl.load_workbook(p, data_only=values)
    return cache[key]

def output():
    return book(outpath())

def sourcepath():
    fs = files("./inputs")
    bs = [p for p in fs if excel(p)]
    need(len(bs) == 1, f"{len(fs)} input files, {len(bs)} readable-format Excel sources; cannot establish source records")
    return bs[0]

aliases = {
    "name": "candidate name|candidate|applicant name|name|full name|applicant",
    "first": "first name|given name",
    "last": "last name|surname|family name",
    "id": "candidate id|applicant id|application id",
    "email": "email|email address|candidate email|e mail",
    "role": "role|job title|position|job role|position applied for|job opening",
    "source": "source|channel|recruitment source|application source|source channel",
    "stage": "stage|current stage|hiring stage|pipeline stage|status|application status|recruitment stage",
    "applied": "applied date|application date|date applied|applied on",
    "entered": "stage entered|stage entry date|stage entered date|status date",
    "hire": "hire date|date hired|hired date",
    "recruiter": "recruiter|recruiter name|owner",
    "row": "source row|original row|source row number",
    "review": "review status|review flag|quality flag|audit flag",
    "days": "days to hire|time to hire|time to hire days",
}
lookup = {a: k for k, v in aliases.items() for a in v.split("|")}

def locate(wb):
    options = []
    for ws in wb:
        for row in ws.iter_rows(max_row=min(ws.max_row, 40)):
            cols = {lookup[norm(c.value)]: c.column for c in row if norm(c.value) in lookup}
            if "stage" in cols and set(cols) & {"id", "email", "name", "first", "last"}:
                options.append((len(cols), ws, row[0].row, cols))
    need(options, "no tracker header with candidate identity and hiring stage")
    _, ws, h, cols = max(options, key=lambda a: a[0])
    return ws, h, cols

def tracker(src=False):
    ws, h, cols = locate(book(sourcepath(), True) if src else output())
    rows = [r for r in range(h + 1, ws.max_row + 1)
            if any(text(ws.cell(r, j).value) for k, j in cols.items()
                   if k not in {"days", "review", "row"} and ws.cell(r,j).data_type != "f")]
    return ws, h, cols, rows

def records(src=False):
    w, _, cols, rows = tracker(src)
    return {r: {k: w.cell(r,j).value for k,j in cols.items()} for r in rows}

def populated(src=False):
    rec = records(src)
    need(rec, "source contains no application records" if src else "tracker has headers/template rows but no application records")
    return rec

def sheettext(ws):
    return "\n".join(" | ".join(text(c.value) for c in row if text(c.value))
                     for row in ws.iter_rows() if any(text(c.value) for c in row))

def other_sheets(pattern):
    w = tracker()[0]
    return [s for s in output() if s != w and re.search(pattern, s.title + " " + sheettext(s)[:200], re.I)]

def briefs():
    return other_sheets(r"brief|insight|narrative|summary|report|findings")

def logs():
    return other_sheets(r"change\s*(log|list|history|register)|audit|changes|cleaning log")

def briefs_text():
    ss = briefs()
    need(ss, "no identifiable in-workbook insight report")
    return "\n".join(sheettext(s) for s in ss)

def logtext():
    ss = logs()
    need(ss, "no identifiable change list")
    return "\n".join(sheettext(s) for s in ss)

def check_schema():
    w,h,c,_ = tracker()
    missing = [k for k in ("stage",) if k not in c]
    if not ({"applied","entered","hire"} & c.keys()):
        missing.append("date field")
    headers = [text(x.value) for x in w[h]]
    ok = not missing and all(headers) and len(set(map(norm,headers))) == len(headers)
    return ok, f"{w.title} row {h}: {headers}; missing={missing}"

def distinct_name(rec):
    return norm(rec.get("name") or (text(rec.get("first")) + " " + text(rec.get("last"))))

def asdate(x):
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    if isinstance(x, (float,int)) and 1 <= x <= 100000:
        return from_excel(x).date()
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%d/%m/%Y","%Y/%m/%d","%d-%b-%Y","%m/%d/%y"):
        try:
            return datetime.strptime(text(x),fmt).date()
        except ValueError:
            pass
    return None

def equivalent(k,a,b):
    if k in {"applied","hire","entered"} and asdate(a):
        return asdate(a) == asdate(b)
    if k == "email":
        return text(a).casefold() == text(b).casefold()
    return norm(a) == norm(b)

def linked():
    src = populated(True)
    dst = populated()
    matches = {}
    for r,d in dst.items():
        ptr = text(d.get("row"))
        if ptr.isdigit() and int(ptr) in src:
            matches[r] = int(ptr)
            continue
        scores = {}
        for i,s in src.items():
            keys = ("email","id")
            strong = any(text(d.get(k)) and equivalent(k,d[k],s.get(k)) for k in keys)
            nm = distinct_name(d)
            if strong or (nm and nm == distinct_name(s)):
                scores[i] = 5 * strong + sum(bool(text(d.get(k))) and equivalent(k,d[k],s.get(k))
                                               for k in ("role","applied","name","id","email"))
        best = [i for i in scores if scores[i] == max(scores.values())]
        need(len(best)==1, f"output row {r} has {len(best)} best source matches; need row-level provenance")
        matches[r] = best[0]
    return src,dst,matches

def countcheck():
    src,dst,m = linked()
    used = set(m.values())
    removed = src.keys() - used
    need(len(used)==len(dst), "one source application appears in multiple cleaned rows")
    def fingerprint(d):
        return tuple((k,norm(v)) for k,v in sorted(d.items()) if k not in {"row","days","review"})
    known = {fingerprint(src[i]) for i in used}
    for i in removed:
        need(fingerprint(src[i]) in known or
             re.search(rf"(?:row\s*#?\s*{i}\b.{{0,100}}(?:duplicat|remov|merg)|(?:duplicat|remov|merg).{{0,100}}\brow\s*{i}\b)",logtext(),re.I),
             f"source row {i} not accounted for")
    return True,f"{len(src)} original applications, {len(dst)} cleaned, {len(removed)} omitted duplicates/documented removals (47 is approximate)"

def trace():
    src,dst,m = linked()
    changes = []
    for r,i in m.items():
        for k,v in src[i].items():
            if k in {"days","review","row"} or not text(v):
                continue
            after = dst[r].get(k)
            if not equivalent(k,v,after):
                lines = logtext().splitlines()
                if not any(norm(v) in norm(line) and (norm(after) in norm(line) if text(after) else
                           re.search("blank|clear|invalid|missing",line,re.I)) for line in lines):
                    changes.append(f"{i}->{r}:{k}")
    return not changes, f"{len(m)} linked records; unexplained changed/lost mapped fields: {changes[:12]}"

def duplicates():
    seen = {}
    for r,d in populated().items():
        key = (text(d.get("email")).casefold() or text(d.get("id")) or distinct_name(d),
               norm(d.get("role")), text(d.get("applied")))
        need(key not in seen, f"possible duplicate application rows {seen.get(key)} and {r}")
        seen[key] = r
    return True,f"{len(seen)} distinct application keys"

def clean():
    rec = populated()
    cols = tracker()[2]
    for r,d in rec.items():
        missing = (not distinct_name(d) and not text(d.get("id")) and not text(d.get("email"))) or not text(d.get("stage"))
        missing |= any(not text(d.get(k)) for k in ("name","role","applied","email") if k in cols)
        if missing:
            flag = text(d.get("review"))
            need((flag and not flag.startswith("=") and re.search("review|missing|incomplete|check",flag,re.I))
                 or re.search(rf"\brow\s*{r}\b.*(?:missing|unknown|unavailable)",logtext(),re.I),
                 f"unflagged missing core field at row {r}")
        for k in ("name","first","last","role","stage","source","recruiter","email"):
            v = d.get(k)
            if v is not None:
                need(isinstance(v,str) and " ".join(v.split())==v, f"{k} at row {r}: non-text or unclean whitespace")
        if text(d.get("email")):
            need(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",d["email"]),f"invalid email at row {r}")
    for k in ("role","stage","source","recruiter","name"):
        groups = defaultdict(set)
        for d in rec.values():
            if text(d.get(k)):
                groups[norm(d[k])].add(d[k])
        need(all(len(v)==1 for v in groups.values()),f"inconsistent {k} spelling/case")
    return True, f"checked core details, naming variants and missing-field flags across {len(rec)} rows"

def dates():
    rec = populated()
    w,_,c,_ = tracker()
    formats = defaultdict(set)
    for r,d in rec.items():
        for k in ("applied","entered","hire"):
            if d.get(k) is not None:
                cell = w.cell(r,c[k])
                need(isinstance(cell.value,date) and cell.is_date,f"{cell.coordinate}: not an Excel date")
                formats[k].add(cell.number_format)
        if d.get("hire") and d.get("applied"):
            need(asdate(d["hire"]) >= asdate(d["applied"]),f"negative hiring interval at row {r}")
    return bool(formats) and all(len(v)==1 for v in formats.values()), f"observed date formats: {dict(formats)}"

def layout():
    ss = other_sheets(r"layout|proposal|field map")
    need(ss,"no field layout proposal found")
    t = "\n".join(sheettext(s) for s in ss)
    ok = re.search(r"approv|propos|confirm",t,re.I)
    if records():
        ok = ok and re.search(r"approved (?:on|by|before)|approval received",t+" "+logtext(),re.I)
    return bool(ok),f"proposal sheets: {[s.title for s in ss]}; populated migration requires recorded prior approval"

def filtercheck():
    w,h,_,rows = tracker()
    refs = [w.auto_filter.ref]+[t.ref for t in w.tables.values() if t.autoFilter]
    end = max(rows or [h+1])
    for ref in filter(None,refs):
        a,b,c,d=openpyxl.utils.range_boundaries(ref)
        if a==1 and b==h and c>=w.max_column and d>=end:
            return True,f"{w.title}!{ref}"
    return False,f"filter ranges {refs} do not cover tracker"

def style():
    w,h,_,_ = tracker()
    return bool(w.tables or all(c.has_style for c in w[h])),f"{w.title} header row {h}, {len(w.tables)} formatted tables"

def highlight():
    w,h,_,rs = tracker()
    regions = list(w.conditional_formatting)
    covered = all(any(any(b.min_row<=r<=b.max_row for b in cf.sqref.ranges) for cf in regions) for r in (rs or [h+1]))
    return covered,f"conditional highlighting ranges: {[str(x.sqref) for x in regions][:8]}"

def listvals(w, expr):
    s = str(expr or "").lstrip("=")
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1].split(",")
    wb = w.parent
    if s in wb.defined_names:
        s = wb.defined_names[s].attr_text
    tab,ref = s.rsplit("!",1) if "!" in s else (w.title,s)
    cells = wb[tab.strip("'").replace("''","'")][ref.replace("$","")]
    if not isinstance(cells,tuple):
        cells = ((cells,),)
    return [text(c.value) for row in cells for c in row if text(c.value)]

def validation():
    w,h,cols,rs = tracker()
    populated()
    fresh = openpyxl.Workbook().active
    tested = 0
    for r in rs:
        for c in w[r]:
            fresh[c.coordinate] = c.value
            v = fresh[c.coordinate].value
            need(c.data_type!="e" and "#REF!" not in text(v),f"{c.coordinate}: Excel error/broken reference")
            if c.data_type=="f":
                cached = book(outpath(),True)[w.title][c.coordinate]
                need(cached.value is not None and cached.data_type!="e",f"{c.coordinate}: no verifiable calculated result for value paste")
                v = cached.value
            for rule in w.data_validations.dataValidation:
                if c.coordinate not in rule: continue
                if v is None and rule.allowBlank: continue
                typ = rule.type
                if typ=="list":
                    allowed = listvals(w,rule.formula1)
                    need(text(v).casefold() in [a.casefold() for a in allowed],f"{c.coordinate}: outside allowed list")
                elif typ in ("date","decimal","whole","textLength"):
                    def number(s):
                        m=re.fullmatch(r"=?DATE\((\d+),\s*(\d+),\s*(\d+)\)",text(s),re.I)
                        if m: s=date(*map(int,m.groups()))
                        if isinstance(s,date): return openpyxl.utils.datetime.to_excel(s,w.parent.epoch)
                        return float(s)
                    x = len(text(v)) if typ=="textLength" else number(v)
                    if typ=="whole": need(x==int(x),f"{c.coordinate}: not whole")
                    a=number(rule.formula1)
                    b=number(rule.formula2) if rule.formula2 is not None else a
                    op=rule.operator or "between"
                    need({"between":a<=x<=b,"notBetween":not a<=x<=b,"greaterThan":x>a,
                          "lessThan":x<a,"equal":x==a,"notEqual":x!=a,"lessThanOrEqual":x<=a,
                          "greaterThanOrEqual":x>=a}[op],f"{c.coordinate}: violates {typ} {op}")
                else:
                    raise ValueError(f"cannot verify {typ} rule at {c.coordinate}")
                tested+=1
    return True,f"copied {len(rs)} data rows in memory; verified values against {tested} applicable nonblank constraints"

def formula_metrics():
    w,_,c,rs = tracker()
    need(rs,"no records to verify derived values")
    if "days" not in c:
        return True,"no days-to-hire column; no particular Excel formula was prescribed"
    for r,d in records().items():
        cell=w.cell(r,c["days"])
        v=book(outpath(),True)[w.title][cell.coordinate].value
        a,b=asdate(d.get("applied")),asdate(d.get("hire"))
        need(v == (b-a).days if a and b else v in (None,""),f"{cell.coordinate}: interval does not match endpoints")
    return True,f"checked days-to-hire values for {len(rs)} applications"

def report():
    s=briefs_text()
    words=len(re.findall(r"\b[\w'-]+\b",s))
    need(60<=words<=1500,f"{words} words; not a short substantive narrative")
    return True,f"{words} words on {[s.title for s in briefs()]} (length proxy; Excel pagination depends on print settings)"

def findings():
    populated(True)
    rec=populated()
    s=briefs_text()
    need(not re.search(r"no candidate records|no source data",s,re.I),"brief disclaims analysis")
    topics=[r"stage|role|channel|pattern",r"bottleneck|stall|delay|wait|slow|conversion|drop.off",r"recommend|next|prioriti|quick win|follow.up|action"]
    return all(re.search(p,s,re.I) for p in topics),f"tested pattern, bottleneck and action coverage for {len(rec)} records"

def visuals():
    ws=tracker()[0]
    return [s for s in output() if s!=ws and (s._charts or s._pivots)]

def evidence_objects():
    ss=visuals()
    return bool(ss),f"separate-sheet Excel objects: {[(s.title,len(s._pivots),len(s._charts)) for s in ss]} (pivot tables, charts)"

def totals():
    rec=populated()
    ss=visuals()
    need(ss,"no supporting pivot/chart worksheet")
    wb=book(outpath(),True)
    for s in ss:
        cells=list(wb[s.title].values)
        for key in ("stage","role","source","recruiter"):
            counts=Counter(norm(d.get(key)) for d in rec.values() if text(d.get(key)))
            if not counts: continue
            for j in range(max(map(len,cells),default=0)-1):
                for start,row in enumerate(cells):
                    if norm(row[j]) not in counts: continue
                    seen={}
                    for line in cells[start:]:
                        label=norm(line[j])
                        n=line[j+1]
                        if not label or not isinstance(n,(int,float)) or label in seen: break
                        if label=="grand total" or label=="total":
                            if n!=sum(counts.values()): seen["bad total"]=n
                            break
                        seen[label]=n
                    if all(seen.get(k)==v for k,v in counts.items()) and all(v==counts[k] for k,v in seen.items()):
                        return True,f"{s.title}: {key} breakdown reconciles to {sum(counts.values())} nonblank tracker values"
    return False,"no verifiable complete adjacent category/count breakdown on pivot/chart sheet; evidence totals not established"

def audit():
    src,dst,m=linked()
    t=logtext()
    topics=[r"type|format|date",r"duplicat",r"missing|blank|null",r"name|label|categor|stage"]
    return all(re.search(p,t,re.I) for p in topics),f"change/audit record checked for type, duplicate, missing and naming review of {len(src)} input rows"

check("Single clearly labeled Excel workbook",lambda:(bool(norm(outpath().stem)) and len(output().sheetnames)>=2,f"{outpath().name}; sheets={output().sheetnames}"))
check("Source available for whole-sheet audit",lambda:(bool(populated(True)),f"{sourcepath().name}: {len(records(True))} source rows"))
check("Analysis-ready tracker fields and unique headers",check_schema)
check("Cleaned application data present",lambda:(bool(populated()),f"{len(records())} application rows"))
check("Source-to-cleaned count reconciliation",countcheck)
check("Candidate field values trace to source or documented corrections",trace)
check("Duplicate applications resolved",duplicates)
check("Candidate details, naming, stages and missing-value handling",clean)
check("Standardized native dates and chronology",dates)
check("Improved layout proposed before migration",layout)
check("Navigable full-range filters",filtercheck)
check("Formatted tidy header row",style)
check("Conditional highlights cover tracker data area",highlight)
check("Fresh-workbook value paste and validation constraints",validation)
check("Derived hiring intervals agree with underlying dates",formula_metrics)
check("Short in-workbook narrative summary",report)
check("Plain-English patterns, bottlenecks and quick wins from real data",findings)
check("Supporting pivot tables or charts on a separate worksheet",evidence_objects)
check("Supporting category totals reconcile to tracker",totals)
check("Detailed in-workbook list of changes",lambda:(len(logtext().split())>=30,f"change record on {[s.title for s in logs()]}: {len(logtext().split())} words"))
check("Documented whole-source data quality audit",audit)
