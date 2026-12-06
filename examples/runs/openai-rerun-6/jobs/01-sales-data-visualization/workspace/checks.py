import csv
import io
import math
import re
import shutil
import subprocess
from collections import defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

INPUT = Path("inputs/sales_data.csv")
OUT = Path("outputs")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(name, fn):
    try:
        evidence = fn()
        status = "PASS"
    except Exception as exc:
        status = "FAIL"
        evidence = str(exc) or type(exc).__name__
    print(f"{status}: {name} - {' '.join(str(evidence).split())}")


@lru_cache(None)
def totals():
    result = defaultdict(Decimal)
    with INPUT.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require({"product_name", "revenue"} <= set(reader.fieldnames or []),
                "missing product_name or revenue in source")
        for n, row in enumerate(reader, 2):
            name = row["product_name"].strip()
            value = Decimal(row["revenue"])
            require(name and value.is_finite(), f"invalid source row {n}")
            result[name] += value
    require(len(result) == 10, f"source has {len(result)} distinct products")
    return dict(result)


@lru_cache(None)
def image(kind):
    path = OUT / f"revenue_by_product_{kind}.png"
    with Image.open(path) as im:
        require(im.format == "PNG", f"{path.name} is not encoded as PNG")
        im.verify()
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, "white")
        bg.alpha_composite(rgba)
        return bg.convert("RGB")


@lru_cache(None)
def pixels(kind):
    im = image(kind).copy()
    im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
    return np.asarray(im)


# Extract large, flat-colored regions by joining overlapping runs on
# consecutive scanlines. This does not depend on a particular chart palette.
@lru_cache(None)
def components(kind):
    rgb = pixels(kind)
    a = rgb.astype(np.int32) // 8
    a = a[:, :, 0] * 1024 + a[:, :, 1] * 32 + a[:, :, 2]
    bg = int(np.bincount(a.ravel()).argmax())
    parent, boxes = [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    prev = []
    for y, row in enumerate(a):
        edges = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1, len(row)]
        curr = []
        j = 0
        for l, r in zip(edges[:-1], edges[1:]):
            c = int(row[l])
            if c == bg or r-l < 3:
                continue
            while j < len(prev) and prev[j][1] <= l:
                j += 1
            k, ids = j, set()
            while k < len(prev) and prev[k][0] < r:
                if prev[k][2] == c:
                    ids.add(root(prev[k][3]))
                k += 1
            if ids:
                i = ids.pop()
                b = boxes[i]
                for t in ids:
                    parent[t] = i
                    p = boxes[t]
                    b[:5] = [min(b[0], p[0]), min(b[1], p[1]),
                             max(b[2], p[2]), max(b[3], p[3]), b[4]+p[4]]
                b[:5] = [min(b[0], l), min(b[1], y), max(b[2], r), y+1, b[4]+r-l]
            else:
                i = len(parent)
                parent.append(i)
                boxes.append([l, y, r, y+1, r-l, c])
            curr.append((l, r, c, i))
        prev = curr
    return sorted((b for i, b in enumerate(boxes) if parent[i] == i and b[4] >= 10),
                  key=lambda b: -b[4])


@lru_cache(None)
def bars():
    boxes = [b for b in components("bar") if min(b[2]-b[0], b[3]-b[1]) >= 4
             and b[4] >= .85*(b[2]-b[0])*(b[3]-b[1])]
    best = None
    for horizontal in (False, True):
        u, v = (1, 0) if horizontal else (0, 1)
        for edge in (v, v+2):
            for ref in boxes[:80]:
                width = ref[u+2]-ref[u]
                group = sorted((b for b in boxes
                                if abs(b[edge]-ref[edge]) <= 2
                                and abs((b[u+2]-b[u])-width) <= max(2, .09*width)),
                               key=lambda b: b[u])
                if len(group) < 3 or any(a[u+2] > b[u]+1 for a, b in zip(group, group[1:])):
                    continue
                score = sum(b[4] for b in group)
                if best is None or score > best[0]:
                    best = score, horizontal, edge, group
    require(best, "no measurable series of aligned rectangular bars")
    return best[1:]


@lru_cache(None)
def pie():
    a = pixels("pie")
    # Sector interiors are normally the largest components; exclude
    # rectangular plot backgrounds, swatches and text.
    parts = [b for b in components("pie")
             if .12 < b[4]/((b[2]-b[0])*(b[3]-b[1])) < .97]
    require(parts, "no sector interiors found")
    parts = [b for b in parts[:24] if b[4] >= parts[0][4]*.025]
    best = None
    angles = np.arange(3600)*math.tau/3600
    cs, sn = np.cos(angles), np.sin(angles)
    for n in range(3, len(parts)+1):
        g = parts[:n]
        x0, y0 = min(b[0] for b in g), min(b[1] for b in g)
        x1, y1 = max(b[2] for b in g), max(b[3] for b in g)
        rx, ry = (x1-x0)/2, (y1-y0)/2
        cx, cy = x0+rx, y0+ry
        fill = sum(b[4] for b in g)/(math.pi*rx*ry)
        if not .75 < fill < 1.08:
            continue
        # Use sector indices rather than color indices: a palette may repeat.
        palette = np.array([a[int((b[1]+b[3])/2), int((b[0]+b[2])/2)]
                            for b in g], dtype=int)
        for j, b in enumerate(g):
            palette[j] = np.array([b[5]//1024, b[5]//32 % 32, b[5] % 32])*8+4
        rings = []
        for rad in (.56, .72, .86):
            xs, ys = (cx+rad*rx*cs).astype(int), (cy+rad*ry*sn).astype(int)
            dist = ((a[ys, xs, None, :].astype(int)-palette)**2).sum(axis=2)
            for j, (l, t, r, b, _, _) in enumerate(g):
                dist[:, j] += 1000000*((xs < l-2)|(xs > r+1)|(ys < t-2)|(ys > b+1))
            rings.append(dist.argmin(axis=1))
        ids = np.where(rings[1] == rings[2], rings[1], rings[0])
        agreement = np.mean((rings[0] == rings[1]) & (rings[1] == rings[2]))
        frac = np.bincount(ids, minlength=n)/len(ids)
        if agreement < .93 or min(frac) < .003:
            continue
        mids = []
        for j in range(n):
            z = np.exp(1j*angles[ids == j]).mean()
            mids.append(np.angle(z))
            if abs(z) < .6:
                break
        else:
            score = agreement - abs(1-fill)*.2
            if best is None or score > best[0]:
                best = score, (cx, cy, rx, ry, frac, mids, palette)
    require(best, "could not measure a coherent set of filled pie sectors")
    return best[1]


# OCR boxes are transformed back to the same pixel coordinate system
# as the geometric measurements. Try deskewing rotated category labels.
@lru_cache(None)
def words(kind, angle, psm):
    exe = shutil.which("tesseract")
    require(exe, "Tesseract OCR unavailable; visible labels cannot be verified")
    a = pixels(kind)
    im = Image.fromarray(a)
    scale = min(2.5, 2400/max(im.size))
    im = im.resize(tuple(round(s*scale) for s in im.size), Image.Resampling.LANCZOS)
    w, h = im.size
    rot = im.rotate(angle, expand=True, fillcolor="white", resample=Image.Resampling.BICUBIC)
    stream = io.BytesIO()
    rot.save(stream, format="PNG")
    proc = subprocess.run([exe, "stdin", "stdout", "--psm", str(psm), "tsv"],
                          input=stream.getvalue(), capture_output=True, timeout=60)
    require(proc.returncode == 0, "OCR process failed")
    out = []
    co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for rec in csv.DictReader(io.StringIO(proc.stdout.decode(errors="replace")), delimiter="\t"):
        text = (rec.get("text") or "").strip()
        if not text or float(rec["conf"]) < 12:
            continue
        l, t, bw, bh = (int(rec[k]) for k in ("left", "top", "width", "height"))
        dx, dy = l+bw/2-rot.width/2, t+bh/2-rot.height/2
        x = (w/2+co*dx-si*dy)/scale
        y = (h/2+si*dx+co*dy)/scale
        out.append((text, x, y, l, t, bw, bh, scale))
    return out


def norm(s):
    return re.sub("[^a-z0-9]", "", s.lower())


@lru_cache(None)
def labels(kind):
    found = defaultdict(list)
    names = {norm(k): k for k in totals()}
    for angle in (0, -45, 45, -90, 90, -30, 30, -60, 60):
        for psm in ((11, 6) if not angle else (11,)):
            ws = words(kind, angle, psm)
            for i, first in enumerate(ws):
                acc, seq = "", []
                for w in ws[i:i+5]:
                    if seq:
                        p = seq[-1]
                        if abs(w[4]+w[6]/2-p[4]-p[6]/2) > max(w[6], p[6])*.8:
                            break
                        if not -4 <= w[3]-p[3]-p[5] <= 2*max(p[6], w[6]):
                            break
                    seq.append(w)
                    acc += norm(w[0])
                    if acc in names:
                        # Keep the first and last word positions for angled labels.
                        found[names[acc]].append((first, w, angle))
                    if not any(k.startswith(acc) for k in names):
                        break
            if len(found) == len(names):
                return found
    return found


def label_report(kind):
    missing = set(totals())-set(labels(kind))
    require(not missing, "could not read full product labels: "+", ".join(sorted(missing)))
    return "OCR matched all 10 source product names"


@lru_cache(None)
def pie_assignment():
    cx, cy, rx, ry, fractions, mids, palette = pie()
    a = pixels("pie")
    mapping = {}
    for name in totals():
        opts = []
        for first, last, angle in labels("pie").get(name, []):
            if angle:
                continue
            left = first[1]-first[5]/(2*first[7])
            right = last[1]+last[5]/(2*last[7])
            y = first[2]
            height = first[6]/first[7]
            # Look immediately left of a legend label for a matching key.
            for b in components("pie"):
                gap = left-b[2]
                if (0 <= gap <= 2.5*height and b[1]-1 <= y <= b[3]+1
                    and b[2]-b[0] >= .5*height and .35*height <= b[3]-b[1] <= 2*height):
                    col = np.array([b[5]//1024, b[5]//32 % 32, b[5] % 32])*8+4
                    ds = ((palette-col)**2).sum(axis=1)
                    hits = np.flatnonzero(ds < 160)
                    if len(hits) == 1:
                        opts.append((-2+gap/(4*height), int(hits[0])))
            x = min(max(cx, left), right)
            theta = math.atan2((y-cy)/ry, (x-cx)/rx)
            delta = np.abs(np.angle(np.exp(1j*(theta-np.array(mids)))))
            j = int(delta.argmin())
            if delta[j] <= fractions[j]*math.pi+.04:
                opts.append((delta[j], j))
        require(opts, f"cannot associate {name} with a visible sector")
        mapping[name] = min(opts)[1]
    require(len(set(mapping.values())) == len(fractions) == 10,
            "sector-label associations are not one-to-one")
    return mapping


def pie_values():
    t = totals()
    total = sum(t.values())
    frac = pie()[4]
    evidence = []
    for name, j in pie_assignment().items():
        expected = float(t[name]/total)
        require(abs(frac[j]-expected) <= .003,
                f"{name}: measured {frac[j]:.2%}, expected {expected:.2%}")
        evidence.append(f"{name} {frac[j]:.1%}")
    return f"full circle allocated against source total {total}: "+", ".join(evidence)


def numeric(text):
    m = re.fullmatch(r"[$₹£€]?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)([kKmM]?)",
                     text.strip())
    if m:
        return float(m[1].replace(",", ""))*{"": 1, "k": 1000, "m": 1000000}[m[2].lower()]


def bar_values():
    horizontal, edge, bs = bars()
    require(len(bs) == 10, f"measured {len(bs)} bars")
    u, v = (1, 0) if horizontal else (0, 1)
    centers = np.array([(b[u]+b[u+2])/2 for b in bs])
    tips = np.array([b[2*v+2-edge] for b in bs])  # opposite edge on value axis
    base = np.median([b[edge] for b in bs])
    assigned = {}
    for name in totals():
        opts = []
        for first, last, angle in labels("bar").get(name, []):
            for w in (first, last):
                pos = (w[1], w[2])
                j = int(abs(centers-pos[u]).argmin())
                b = bs[j]
                # For angled text use the endpoint nearest the plotting baseline.
                d = abs(centers[j]-pos[u])
                if d <= .7*(b[u+2]-b[u]):
                    opts.append((abs(pos[v]-base)*(.8 if angle else .05)+d, j))
        require(opts, f"could not localize bar label {name}")
        assigned[name] = min(opts)[1]
    require(len(set(assigned.values())) == 10, "ambiguous bar-to-label mapping")
    expected = np.zeros(10)
    for name, j in assigned.items():
        expected[j] = float(totals()[name])

    # Calibrate using printed axis ticks, independently of expected revenues.
    ws = words("bar", 0, 11) + words("bar", 0, 6)
    ticks = []
    nums = []
    for w in ws:
        val = numeric(w[0])
        if val is None:
            continue
        pos = (w[1], w[2])
        nums.append((pos[u], pos[v], val))
        if pos[u] < bs[0][u] or pos[u] > bs[-1][u+2]:
            ticks.append((pos[v], pos[u], val))
    models = []
    for x, side, val in ticks:
        for xx, ss, vv in ticks:
            if abs(xx-x) < max(12, .25*max(abs(tips-base))) or abs(ss-side) > 20:
                continue
            slope = (vv-val)/(xx-x)
            if slope*(1 if horizontal else -1) <= 0:
                continue
            offset = val-slope*x
            support = {z for p, s, z in ticks if abs(s-side) < 24
                       and abs(slope*p+offset-z) <= abs(slope)*2}
            models.append((len(support), abs(xx-x), slope, offset))
    annotated = all(any(abs(p-centers[j]) <= (bs[j][u+2]-bs[j][u])*.65
                        and abs(q-tips[j]) <= max(30, .1*abs(tips[j]-base))
                        and abs(z-expected[j]) <= .51
                        for p, q, z in nums) for j in range(10))
    if models:
        _, _, slope, offset = max(models)
        vals = slope*tips+offset
        for name, j in assigned.items():
            require(abs(vals[j]-expected[j]) <= max(1, 2.8*abs(slope)),
                    f"{name}: axis-calibrated bar {vals[j]:.2f}, expected {expected[j]:.2f}")
        method = f"axis-calibrated tips (resolution {abs(slope):.2f} revenue/pixel)"
    else:
        require(annotated, "no verifiable value axis or complete numeric bar annotations")
        lengths = abs(tips-base)
        factor = np.median(lengths/expected)
        require(max(abs(lengths-factor*expected)) <= 3, "bar lengths disagree with annotations")
        method = "numeric annotations and proportional lengths"
    return method+" matched "+", ".join(f"{k}={v}" for k, v in totals().items())


def count_report(count, mark):
    require(count == len(totals()), f"found {count} {mark}; expected 10")
    return f"measured {count} distinct {mark}"


if __name__ == "__main__":
    for kind in ("pie", "bar"):
        check(f"Required {kind} PNG", lambda k=kind:
              f"revenue_by_product_{k}.png decoded at {image(k).width}x{image(k).height}")
    check("Pie chart represents ten products", lambda: count_report(len(pie()[4]), "sectors"))
    check("Bar graph represents ten products", lambda: count_report(len(bars()[2]), "bars"))
    for kind in ("pie", "bar"):
        check(f"Readable and accurate {kind} product labels", lambda k=kind: label_report(k))
    check("Pie slices distribute the total revenue by product", pie_values)
    check("Bar values match revenue summed per product", bar_values)
