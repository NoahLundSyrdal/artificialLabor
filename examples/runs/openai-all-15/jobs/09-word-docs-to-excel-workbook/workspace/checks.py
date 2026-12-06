from pathlib import Path
from datetime import date, datetime
from itertools import chain
import math
import re
import warnings

import openpyxl
from openpyxl.formula import Tokenizer
from openpyxl.formula.translate import Translator
from openpyxl.styles.numbers import is_date_format
from openpyxl.utils.cell import get_column_letter, range_boundaries
from openpyxl.utils.datetime import to_excel

I, O = Path("inputs"), Path("outputs")
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(title, fn):
    try:
        detail = fn()
        result = "PASS"
    except Exception as exc:
        detail = str(exc) or type(exc).__name__
        result = "FAIL"
    print(f"{result}: {title} - {' '.join(str(detail).split())}")


def single():
    files = sorted(p for p in O.rglob("*") if p.is_file())
    require(len(files) == 1 and files[0].suffix.lower() == ".xlsx",
            f"expected one .xlsx; found {[p.name for p in files]}")
    return files[0].name


check("Single review workbook delivered", single)
wb = None
source = ""


def load():
    global wb
    paths = sorted(p for p in O.rglob("*") if p.suffix.lower() == ".xlsx")
    require(len(paths) == 1, "cannot identify a unique workbook")
    wb = openpyxl.load_workbook(paths[0], data_only=False)
    return f"{paths[0].name} opens; {len(wb.sheetnames)} tabs"


def read_source():
    global source
    source = (I / "employee_onboarding_form.md").read_text(encoding="utf-8-sig")
    require(source.strip(), "empty template")
    return f"{len(source.splitlines())} template lines"


check("Readable Excel workbook", load)
check("Readable client template", read_source)

names = ["1-Personal Info", "2-Address", "3-Employment", "4-Tax Info",
         "5-Direct Deposit", "6-Benefits", "7-Equipment", "8-Acknowledgments"]
states = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
# Label, input contract. A slash separates dropdown options.
spec = [
    """Full Legal Name
Preferred Name
Date of Birth|date
Social Security Number|ssn
Personal Email|email
Personal Phone|phone
Emergency Contact Name
Emergency Contact Phone|phone
Emergency Contact Relationship|Spouse/Parent/Sibling/Friend/Other""",
    """Street Address
Apartment/Unit
City
State|states
ZIP Code|zip
Country|USA/Canada/Other""",
    """Position Title
Department|Engineering/Sales/Marketing/HR/Finance/Operations
Manager Name
Start Date|date
Employment Type|Full-Time/Part-Time/Contract
Work Location|Office/Remote/Hybrid
Annual Salary|money
Pay Frequency|Weekly/Bi-Weekly/Monthly""",
    """Federal Filing Status|Single/Married Filing Jointly/Head of Household
Number of Allowances|integer
Additional Withholding|money
State Filing Status""",
    """Bank Name
Account Type|Checking/Savings
Routing Number|routing
Account Number
Deposit Type|Full Amount/Partial
Partial Amount|money""",
    """Health Insurance|Employee Only/Employee + Spouse/Employee + Children/Family/Decline
Dental Insurance|Yes/No
Vision Insurance|Yes/No
401(k) Enrollment|Yes/No
401(k) Contribution %|percent
Life Insurance|1x Salary/2x Salary/Decline
HSA Contribution per Paycheck|money""",
    """Computer Type|Laptop/Desktop
Operating System|Windows/Mac
Software Licenses Needed
Building Access Card|Required/Not Required
Parking Pass|Required/Not Required""",
    """Employee Handbook Received|Yes/No
Handbook Date|date
Code of Conduct Signed|Yes/No
Code of Conduct Date|date
NDA Signed|Yes/No
NDA Date|date
Background Check Authorized|Yes/No
Background Check Date|date
Processed By (HR)
Processing Date|date
Employee ID Assigned
HR Notes"""
]
fields = {n: [tuple((line + "|text").split("|")[:2]) for line in s.splitlines()]
          for n, s in zip(names, spec)}


def tabs():
    require(wb.sheetnames == names, f"actual order {wb.sheetnames}")
    require(all(wb[n].sheet_state == "visible" for n in names), "hidden section")
    return ", ".join(names)


check("Eight visible sections in template order with specified tab names", tabs)


def cells(s):
    return list(s._cells.values())


def key(v):
    return " ".join(str(v or "").strip().rstrip(":").split()).casefold()


def locate(s, label):
    hits = [c for c in cells(s) if key(c.value) == key(label)]
    for c in sorted(hits, key=lambda c: (c.row, c.column)):
        x = s.cell(c.row, c.column + 1)
        if x.value is None or x.protection.locked is False:
            return c, x
    raise ValueError(f"no labeled input for {label}")


def aggregate(items, fn):
    ok, bad = [], []
    for item in items:
        try:
            ok.append(str(fn(item)))
        except Exception as exc:
            bad.append(f"{item}: {exc}")
    require(not bad, "; ".join(bad))
    return ", ".join(ok)


def norm(v):
    v = re.sub(r"^[#>\s]+|[*`]|_{2,}|\[\s*\]", " ", str(v))
    return " ".join(re.findall(r"[^\W_]+", v.casefold()))


def trace(n):
    require(source, "no template")
    parts = re.split(r"(?im)^(?=#{1,6}\s+Section\s+\d+\s*:)", source)
    require(len(parts) == 9, f"found {len(parts)-1} source sections")
    idx = names.index(n) + 1
    lines = (parts[0] if idx == 1 else "") + "\n" + parts[idx]
    s = wb[n]
    texts = [norm(c.value) for c in cells(s) if isinstance(c.value, str)]
    all_text = " " + " ".join(texts) + " "
    missing = []
    for line in lines.splitlines():
        # Checkbox choices can be supplied by a dropdown rather than repeated
        # on the face of the form. They are independently checked below.
        a = norm(re.split(r"\[\s*\]", line)[0])
        if a and f" {a} " not in all_text:
            missing.append(a)
    require(not missing, f"missing template text {missing}")
    return f"matched non-placeholder wording from source section {idx}"


def color(c):
    return c.value[-6:].upper() if c and c.type == "rgb" else ""


def fill(c, rgb):
    return c.fill.patternType == "solid" and color(c.fill.fgColor) == rgb


def entry(s, item, mode):
    label, kind = item
    l, c = locate(s, label)
    if mode == "field":
        require(c.value is None and c.data_type != "f", f"{c.coordinate} not a blank input")
    elif mode == "style":
        require(l.font.bold and l.alignment.horizontal in (None, "general", "left"),
                f"{l.coordinate} not a bold left label")
        require(fill(c, "FFFFC0"), f"{c.coordinate} not light yellow")
        require(all(getattr(c.border, side, None) and getattr(c.border, side).style
                    for side in ("left", "right", "top", "bottom")), "missing input border")
    elif mode == "format":
        fmt = c.number_format
        if kind == "date":
            require(is_date_format(fmt), f"not a date display: {fmt}")
        if kind == "money":
            require(re.search(r"[$€£]|USD", fmt, re.I), f"not currency: {fmt}")
        if label in ("Social Security Number", "Routing Number", "Account Number", "ZIP Code",
                     "Employee ID Assigned"):
            require("@" in fmt or re.search(r"0{4,}", fmt), f"may lose leading zeros: {fmt}")
        if kind == "percent":
            require(not re.search(r'(?<!\\)%(?!")', fmt),
                    f"display scales 0–100 inputs by another factor of 100: {fmt}")
    return c.coordinate


def header(s):
    candidates = [c for c in cells(s) if isinstance(c.value, str) and
                  re.match(r"(Employee Onboarding Form|Section \d+:)", c.value, re.I)]
    require(candidates, "no form or section header")
    styled = [c.coordinate for c in candidates if c.font.bold and
              color(c.font.color) == "FFFFFF" and fill(c, "1F4E79")]
    require(styled, "no bold white-on-dark-blue title or section header")
    return ", ".join(styled)


def protection(s):
    require(s.protection.sheet, "sheet protection off")
    expected = {locate(s, label)[1].coordinate for label, _ in fields[s.title]}
    unlocked = {c.coordinate for c in cells(s) if c.protection.locked is False}
    require(expected <= unlocked, f"locked inputs {sorted(expected-unlocked)}")
    for addr in unlocked - expected:
        c = s[addr]
        require(c.value is None and fill(c, "FFFFC0") and c.column > 1 and
                s.cell(c.row, c.column - 1).value, f"undesignated unlocked cell {addr}")
    for d in chain(s.column_dimensions.values(), s.row_dimensions.values()):
        require(d.protection.locked is not False, "whole row/column unlocked")
    return f"{len(expected)} template inputs editable; {len(unlocked-expected)} other designated inputs"


# Small formula interpreter for checking this form without relying on stale
# cached Excel results. Unsupported expressions raise rather than pass.
def flat(args):
    for a in args:
        if isinstance(a, list):
            yield from flat(a)
        else:
            yield a


def num(v):
    if v is None or v == "":
        return 0
    return float(v)


def text(v):
    return "" if v is None else str(v)


def truth(v):
    return bool(v)


def ref(s, token, env, seen):
    t = token.replace("$", "")
    if "!" in t:
        sh, t = t.rsplit("!", 1)
        s = wb[sh.strip("'").replace("''", "'")]
    if not re.fullmatch(r"[A-Za-z]{1,3}[1-9]\d*(?::[A-Za-z]{1,3}[1-9]\d*)?", t):
        defs = getattr(s, "defined_names", {})
        obj = defs.get(t) or wb.defined_names.get(t)
        require(obj is not None, f"unknown name {t}")
        require(("name", t) not in seen, "cyclic name")
        return evaluate(s, obj.attr_text, env, seen | {("name", t)})
    x, y, X, Y = range_boundaries(t.upper())
    require((X-x+1)*(Y-y+1) <= 100000, "range too large")
    vals = []
    for row in range(y, Y+1):
        for col in range(x, X+1):
            c = s.cell(row, col)
            k = (s.title, c.coordinate)
            if k in env:
                v = env[k]
            elif c.data_type == "f":
                require(k not in seen, "cyclic formula")
                v = evaluate(s, c.value, env, seen | {k})
            else:
                v = c.value
            vals.append(v)
    return vals if ":" in t else vals[0]


def compare(a, b, op):
    if isinstance(a, str) or isinstance(b, str):
        if a is None or b is None or isinstance(a, str) and isinstance(b, str):
            a, b = text(a).casefold(), text(b).casefold()
        elif op in ("=", "<>"):
            return op == "<>"
        else:
            # Excel sorts text after numbers
            a, b = int(isinstance(a, str)), int(isinstance(b, str))
    else:
        a, b = num(a), num(b)
    return {"=": a == b, "<>": a != b, "<": a < b, ">": a > b,
            "<=": a <= b, ">=": a >= b}[op]


def func(f, a):
    v = list(flat(a))
    nums = [x for x in v if isinstance(x, (float, int)) and not isinstance(x, bool)]
    if f == "SUM": return sum(nums)
    if f == "AVERAGE": return sum(nums)/len(nums)
    if f == "SUBTOTAL": return func({9:"SUM",109:"SUM",1:"AVERAGE",101:"AVERAGE"}[int(a[0])], a[1:])
    if f == "COUNT": return len(nums)
    if f == "COUNTA": return sum(x is not None for x in v)
    if f == "AND": return all(map(truth, v))
    if f == "OR": return any(map(truth, v))
    if f == "NOT": return not truth(a[0])
    if f == "LEN": return len(text(a[0]))
    if f == "ISTEXT": return isinstance(a[0], str)
    if f == "ISBLANK": return a[0] is None
    if f == "VALUE": return float(a[0])
    if f == "INT": return math.floor(num(a[0]))
    if f == "ROUND": return round(num(a[0]), int(a[1]))
    if f == "TRIM": return " ".join(text(a[0]).split())
    if f == "SUBSTITUTE": return text(a[0]).replace(text(a[1]), text(a[2]))
    if f == "LEFT": return text(a[0])[:int(a[1]) if len(a)>1 else 1]
    if f == "RIGHT": return text(a[0])[-(int(a[1]) if len(a)>1 else 1):]
    if f == "MID": return text(a[0])[int(a[1])-1:int(a[1])-1+int(a[2])]
    if f in ("FIND", "SEARCH"):
        needle, hay = map(text, a[:2])
        if f == "SEARCH": needle, hay = needle.lower(), hay.lower()
        return hay.index(needle, int(a[2])-1 if len(a)>2 else 0)+1
    if f == "DATE": return to_excel(datetime(*map(int, a)), wb.epoch)
    if f == "TODAY": return to_excel(date.today(), wb.epoch)
    if f == "DAYS": return num(a[0])-num(a[1])
    if f == "DATEDIF" and str(a[2]).lower()=="d": return num(a[1])-num(a[0])
    raise NotImplementedError(f"unsupported function {f}")


def evaluate(s, formula, env, seen=frozenset()):
    tokens = [t for t in Tokenizer("=" + str(formula).lstrip("=")).items if t.type != "WSPACE"]
    i = 0
    prec = {"=":1,"<>":1,"<":1,"<=":1,">":1,">=":1,"&":2,"+":3,"-":3,"*":4,"/":4,"^":5}

    def parse(level=0):
        nonlocal i
        t = tokens[i]
        i += 1
        if t.type == "OP_PRE":
            child = parse(6)
            lhs = lambda: (-1 if t.value=="-" else 1)*num(child())
        elif t.type == "PAREN" and t.subtype=="OPEN":
            lhs = parse()
            require(tokens[i].subtype=="CLOSE", "invalid parentheses")
            i += 1
        elif t.type=="FUNC" and t.subtype=="OPEN":
            f, args = t.value[:-1].upper(), []
            while tokens[i].subtype!="CLOSE":
                args.append(parse())
                if tokens[i].type=="SEP": i+=1
                else: break
            require(tokens[i].subtype=="CLOSE", "invalid arguments")
            i+=1

            def lhs():
                if f=="IF": return args[1]() if truth(args[0]()) else (args[2]() if len(args)>2 else False)
                if f in ("IFERROR","ISNUMBER","ISERROR"):
                    try: val = args[0]()
                    except (ValueError, ZeroDivisionError, TypeError):
                        return args[1]() if f=="IFERROR" else f=="ISERROR"
                    return val if f=="IFERROR" else f=="ISNUMBER" and type(val) in (int,float)
                return func(f, [arg() for arg in args])
        elif t.type=="OPERAND":
            def lhs():
                if t.subtype=="TEXT": return t.value[1:-1].replace('""','"')
                if t.subtype=="NUMBER": return float(t.value)
                if t.subtype=="LOGICAL": return t.value.upper()=="TRUE"
                if t.subtype=="RANGE": return ref(s,t.value,env,seen)
                raise ValueError(t.value)
        else: raise ValueError(f"unexpected token {t.value}")
        while i<len(tokens):
            op = tokens[i].value
            if tokens[i].type=="OP_POST" and op=="%":
                old=lhs
                lhs=lambda old=old: num(old())/100
                i+=1
                continue
            if tokens[i].type!="OP_IN" or prec.get(op,-1)<level: break
            i+=1
            rhs=parse(prec[op]+1)
            def binary(left=lhs,right=rhs,op=op):
                a,b=left(),right()
                if prec[op]==1: return compare(a,b,op)
                if op=="&": return text(a)+text(b)
                a,b=num(a),num(b)
                if op=="+": return a+b
                if op=="-": return a-b
                if op=="*": return a*b
                if op=="/": return a/b
                return a**b
            lhs=binary
        return lhs
    result=parse()
    require(i==len(tokens), "trailing tokens")
    return result()


tests = {
    "date": ([to_excel(datetime(2000,5,12))], ["not a date"]),
    "money": ([1234.56], ["abc"]),
    "integer": ([0,2], [1.5,"two"]),
    "percent": ([0,5,100], [-1,101,"five"]),
    "ssn": (["012-34-5678"], ["123456789","ABC-DE-FGHI"]),
    "phone": (["(555) 555-5555"], ["abc","123"]),
    "zip": (["01234"], ["abcde","123"]),
    "email": (["name@example.com"], ["not-an-email"]),
    "routing": (["012345678"], ["12345678","1234567890"])
}


def validation(s, item):
    label,kind=item
    c=locate(s,label)[1]
    rules=[d for d in s.data_validations.dataValidation if c.coordinate in d]
    require(len(rules)==1, f"{c.coordinate} has {len(rules)} rules")
    d=rules[0]
    require(d.showErrorMessage and d.errorStyle in (None,"stop"), "invalid entries not blocked")
    if "/" in kind or kind=="states":
        require(d.type=="list" and not d.showDropDown,"missing or suppressed dropdown")
        val=evaluate(s,d.formula1,{})
        vals=val if isinstance(val,list) else str(val).split(",")
        expected=states if kind=="states" else kind.split("/")
        if kind=="states":
            require(set(expected)<=set(vals) and all(re.fullmatch("[A-Z]{2}",str(x)) for x in vals),
                    "incomplete or invalid state codes")
        else:
            require(len(vals)==len(expected) and set(vals)==set(expected), f"choices {vals}")
    else:
        def bound(f,env):
            raw="="+str(f).lstrip("=")
            first=str(d.sqref).split()[0].split(":")[0]
            return evaluate(s,Translator(raw,origin=first).translate_formula(c.coordinate),env)
        def accepts(v):
            env={(s.title,c.coordinate):v}
            if d.type=="custom":
                return bool(bound(d.formula1,env))
            require(d.type in ("whole","decimal","date","textLength"),f"unexpected {d.type} rule")
            x=len(text(v)) if d.type=="textLength" else v
            if not isinstance(x,(float,int)): return False
            if d.type=="whole" and x!=int(x): return False
            a=bound(d.formula1,env)
            op=d.operator or "between"
            if op in ("between","notBetween"):
                return (a<=x<=bound(d.formula2,env))==(op=="between")
            return compare(x,a,{"equal":"=","notEqual":"<>","greaterThan":">","lessThan":"<",
                                "greaterThanOrEqual":">=","lessThanOrEqual":"<="}[op])
        good,bad=tests[kind]
        for expected,vs in ((True,good),(False,bad)):
            for v in vs:
                require(accepts(v)==expected, f"{c.coordinate} {'rejects' if expected else 'accepts'} {v!r}")
    return f"{label}@{c.coordinate}"


for n in names:
    check(f"{n}: source headings, wording and instructions",lambda:trace(n))
    for mode,title in [("field","all specified fields present and ready for entry"),
                       ("style","bold left labels and yellow bordered input cells"),
                       ("format","input number and identifier formats")]:
        check(f"{n}: {title}",lambda:aggregate(fields[n],lambda item:entry(wb[n],item,mode)))
    check(f"{n}: header style",lambda:header(wb[n]))
    check(f"{n}: protected layout with designated inputs unlocked",lambda:protection(wb[n]))
    check(f"{n}: validations on the corresponding inputs",lambda:aggregate(
        [i for i in fields[n] if i[1]!="text"],lambda item:validation(wb[n],item)))


def operand(n,label,v):
    return ((names[n],locate(wb[names[n]],label)[1].coordinate),v)


def formula_test(n,addr,label,cases):
    s=wb[names[n]]
    c=s[addr]
    require(c.data_type=="f",f"missing formula at {addr}")
    require(any(key(x.value)==key(label) and x.row==c.row for x in cells(s)), "missing result label")
    for env,expected in cases:
        val=evaluate(s,c.value,dict(env))
        match=(isinstance(val,(float,int)) and math.isclose(val,expected,abs_tol=1e-6)
               if isinstance(expected,(float,int)) else val==expected)
        require(match,f"expected {expected!r}, got {val!r}")
    return f"{addr}: {c.value}; {len(cases)} scenario results matched"


for row,period,label in [(12,52,"Weekly Rate"),(13,26,"Bi-Weekly Rate"),(14,12,"Monthly Rate")]:
    check(f"Employment {label}",lambda:formula_test(2,f"D{row}",label,[
        ([operand(2,"Annual Salary",v)], "" if v is None else v/period)
        for v in (None,0,62400,98765.43)]))

check("Annual 401k Contribution",lambda:formula_test(5,"D10","Annual 401k Contribution",[
    ([operand(2,"Annual Salary",salary),operand(5,"401(k) Enrollment",enrolled),
      operand(5,"401(k) Contribution %",pct)],salary*pct/100 if enrolled=="Yes" else 0)
    for salary,enrolled,pct in [(60000,"Yes",5),(72000,"Yes",12),(60000,"No",5),(42000,"Yes",0)]]))

acks=[label for label,k in fields[names[7]] if k=="Yes/No"]
check("Onboarding Status",lambda:formula_test(7,"D15","Onboarding Status",[
    ([operand(7,l,"Yes" if mask&(1<<i) else "No") for i,l in enumerate(acks)],
     "COMPLETE" if mask==15 else "INCOMPLETE") for mask in range(16)]))


def formula_styles():
    cs=[c for s in wb.worksheets for c in cells(s) if c.data_type=="f"]
    require(cs,"no formulas")
    bad=[f"{c.parent.title}!{c.coordinate}" for c in cs if not c.protection.locked or not fill(c,"E0E0E0")]
    require(not bad,f"incorrect result style/protection: {bad}")
    return f"{len(cs)} locked light-gray formula cells"


check("Calculated cell style and locking",formula_styles)


def recalc():
    props=wb.calculation
    require(props is None or props.calcMode!="manual","manual calculation selected")
    return "automatic recalculation not disabled"


check("Recalculation on entry",recalc)


def dependencies(s,formula,seen=None):
    seen=set() if seen is None else seen
    out=set()
    for t in Tokenizer(formula).items:
        if t.type!="OPERAND" or t.subtype!="RANGE": continue
        a=t.value.replace("$","")
        sh=s
        if "!" in a:
            sn,a=a.rsplit("!",1)
            sh=wb[sn.strip("'").replace("''","'")]
        if not re.fullmatch(r"[A-Za-z]+\d+(?::[A-Za-z]+\d+)?",a): continue
        x,y,X,Y=range_boundaries(a)
        require((X-x+1)*(Y-y+1)<100000,"range too large")
        for r in range(y,Y+1):
            for col in range(x,X+1):
                c=sh.cell(r,col)
                k=(sh.title,c.coordinate)
                if k in seen: continue
                seen.add(k)
                if c.data_type=="f": out.update(dependencies(sh,c.value,seen))
                elif c.protection.locked is False: out.add(k)
    return out


def extra(kind):
    errors=[]
    for s in wb.worksheets:
        for c in cells(s):
            if c.data_type!="f": continue
            f=c.value.upper()
            if kind=="average" and not re.search(r"AVERAGE\(|SUBTOTAL\((?:101|1),|/COUNT\(",f): continue
            if kind=="subtotal" and not re.search(r"SUM\(|SUBTOTAL\((?:109|9),|\+",f): continue
            if kind=="date difference" and not re.search(r"DAYS\(|DATEDIF\(|-",f): continue
            try:
                deps=sorted(dependencies(s,c.value))
                dates=[k for k in deps if is_date_format(wb[k[0]][k[1]].number_format)]
                if kind=="date difference":
                    if not dates: continue
                    require(len(dates)==2 or len(dates)==1 and "TODAY()" in f,
                            "expected two date operands")
                elif len(deps)<2: continue
                for base in (7,19):
                    env={k:base+i*3 for i,k in enumerate(deps)}
                    if kind=="date difference":
                        today=to_excel(date.today(),wb.epoch)
                        env.update({k:today-base*(i+1) for i,k in enumerate(dates)})
                        want=base
                        got=abs(num(evaluate(s,c.value,env)))
                    else:
                        want=sum(env.values())/(len(env) if kind=="average" else 1)
                        got=evaluate(s,c.value,env)
                    require(isinstance(got,(float,int)) and math.isclose(got,want),
                            f"expected {want}, got {got!r}")
                return f"{s.title}!{c.coordinate}: {c.value}; two input sets verified"
            except Exception as e:
                errors.append(f"{s.title}!{c.coordinate}: {e}")
    raise ValueError("; ".join(errors) or "no corresponding calculation linked to editable inputs")


for k in ("subtotal","average","date difference"):
    check(f"Updating {k} calculation",lambda:extra(k))


def formulas_clean():
    count=0
    for s in wb.worksheets:
        for c in cells(s):
            require(c.data_type!="e",f"{s.title}!{c.coordinate}: {c.value}")
            if c.data_type=="f":
                try:
                    evaluate(s,c.value,{})
                except Exception as e:
                    raise ValueError(f"{s.title}!{c.coordinate}: {e}")
                count+=1
    return f"{count} formulas evaluated with the draft's initial inputs"


check("No broken calculations on the unfilled form",formulas_clean)
