"""A/B of two logs of the same example (os 4 vs os 16): per table and per column, the range of (B - A).
Tables are report.table blocks (a header line, a line of dashes, rows).  Lines outside tables are paired by their
text with the numbers taken out.  Columns named 's' (timings) are left out.  Usage: ab.py A.log B.log [--rows]"""
import re, sys
NUM = re.compile(r"(?<![A-Za-z_])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?![A-Za-z_])")

def tables(lines):
    out, i, used = [], 0, set()
    while i < len(lines) - 1:
        if re.fullmatch(r"\s*-+(\s+-+)+\s*", lines[i + 1]) and lines[i].strip():
            spans = [m.span() for m in re.finditer(r"-+", lines[i + 1])]
            head = [lines[i][a:b].strip() if k < len(spans) - 1 else lines[i][a:].strip() for k, (a, b) in enumerate(spans)]
            # right-aligned columns: a cell ends where its dashes end
            ends = [b for _, b in spans]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip() and not re.fullmatch(r"\s*-+(\s+-+)+\s*", lines[j + 1] if j + 1 < len(lines) else ""):
                cells, a = [], 0
                for b in ends[:-1]:
                    cells.append(lines[j][a:b].strip()); a = b
                cells.append(lines[j][a:].strip())
                rows.append(cells); j += 1
            title = next((lines[k].strip() for k in range(i - 1, max(i - 4, -1), -1) if lines[k].strip()), "")
            out.append((title, head, rows)); used.update(range(i, j)); i = j
        else:
            i += 1
    return out, used

def fnum(s):
    try:
        return float(s)
    except ValueError:
        return None

def main(a_path, b_path, show_rows):
    A, B = open(a_path).read().splitlines(), open(b_path).read().splitlines()
    ta, ua = tables(A); tb, ub = tables(B)
    print(f"tables: {len(ta)} vs {len(tb)}")
    for k, ((title, head, ra), (title_b, head_b, rb)) in enumerate(zip(ta, tb)):
        print(f"\n[{k}] {title[:150]}")
        if head != head_b or len(ra) != len(rb):
            print(f"    STRUCTURE DIFFERS: {len(ra)} rows x {len(head)} cols vs {len(rb)} x {len(head_b)}"); continue
        for c, name in enumerate(head):
            if name == "s":
                continue
            d, txt = [], 0
            for x, y in zip(ra, rb):
                fx, fy = fnum(x[c]), fnum(y[c])
                if fx is not None and fy is not None:
                    d.append((fy - fx, x[c], y[c], x[0] + " " + (x[1] if len(x) > 1 else "")))
                elif x[c] != y[c]:
                    txt += 1
            if not d and not txt:
                continue
            if d:
                lo, hi = min(d), max(d)
                moved = sum(1 for v in d if abs(v[0]) > 5e-3)
                line = f"    {name:28s} n {len(d):3d}  moved {moved:3d}  B-A {lo[0]:+7.2f} … {hi[0]:+7.2f}"
                if moved:
                    line += f"   (min at '{lo[3]}': {lo[1]} -> {lo[2]}; max at '{hi[3]}': {hi[1]} -> {hi[2]})"
                print(line)
            if txt:
                print(f"    {name:28s} TEXT CELLS DIFFER in {txt} rows: " + "; ".join(f"'{x[0]} {x[1] if len(x) > 1 else ''}': {x[c]} -> {y[c]}" for x, y in zip(ra, rb) if x[c] != y[c] and (fnum(x[c]) is None or fnum(y[c]) is None))[:600])
            if show_rows and d:
                for v in d:
                    print(f"        {v[3]:30s} {v[1]:>9s} -> {v[2]:>9s}  {v[0]:+.2f}")
    # lines outside the tables
    la = [l for i, l in enumerate(A) if i not in ua and l.strip()]
    lb = [l for i, l in enumerate(B) if i not in ub and l.strip()]
    print(f"\nlines outside tables: {len(la)} vs {len(lb)}")
    skel = lambda s: NUM.sub("#", s)
    if [skel(x) for x in la] != [skel(x) for x in lb]:
        import difflib
        n = 0
        for l in difflib.unified_diff([skel(x) for x in la], [skel(x) for x in lb], lineterm="", n=0):
            if not l.startswith(("---", "+++", "@@")):
                print("    TEXT " + l[:230]); n += 1
                if n > 60: print("    ..."); break
    else:
        for x, y in zip(la, lb):
            nx, ny = NUM.findall(x), NUM.findall(y)
            if nx != ny and " s)" not in x and "[" not in x[-12:]:
                ds = [float(q) - float(p) for p, q in zip(nx, ny)]
                if max(abs(v) for v in ds) > 5e-3:
                    print("    A " + x[:200]); print("    B " + y[:200])

main(sys.argv[1], sys.argv[2], "--rows" in sys.argv)
