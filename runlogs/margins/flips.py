import re, sys
def load(p):
    d = {}
    for l in open(p):
        if not l.startswith("ROW"): continue
        m = re.match(r"ROW k (\S+) ph (\S+) CFR (\S+) bo (\S+) \| (.*)", l)
        k, ph, cfr, bo, rest = m.groups()
        for a, ac, ev in re.findall(r"(\d+): (-?[\d.]+)/(-?[\d.]+)", rest):
            d[(float(k), float(ph), float(cfr), float(bo), float(a))] = (float(ac), float(ev))
    return d
a, b = load(sys.argv[1]), load(sys.argv[2])
M, AT, ET = 0.30, -45.0, -25.0
keys = sorted(set(a) & set(b))
da = [(b[k][0] - a[k][0], k) for k in keys]; de = [(b[k][1] - a[k][1], k) for k in keys]
print(len(keys), "points; ACLR1 d", min(da), max(da)); print("EVM d", min(de), max(de))
print("ACLR1 moves > 0:"); [print("  ", k, a[k][0], "->", b[k][0], f"{d:+.2f}") for d, k in da if d > 0.005]
ok = lambda v: v[0] + M <= AT and v[1] <= ET
print("pass/fail flips (ACLR margin = -45.30 - ACLR, EVM margin = -25.00 - EVM; positive = meets):")
for k in keys:
    if ok(a[k]) != ok(b[k]):
        print(f"  k {k[0]:g} ph {k[1]:.0f} CFR {k[2]} bo {k[3]:.0f} @ {k[4]:.0f}: os4 ACLR {a[k][0]:.2f} ({AT-M-a[k][0]:+.2f}) EVM {a[k][1]:.2f} ({ET-a[k][1]:+.2f}) {'meets' if ok(a[k]) else 'fails'}"
              f"  |  os16 ACLR {b[k][0]:.2f} ({AT-M-b[k][0]:+.2f}) EVM {b[k][1]:.2f} ({ET-b[k][1]:+.2f}) {'meets' if ok(b[k]) else 'fails'}")
print("knife-edge on either grid (|margin| < 0.05 dB on the binding quantity), no flip:")
for k in keys:
    if ok(a[k]) == ok(b[k]):
        for nm, v in (("os4", a[k]), ("os16", b[k])):
            ms = (AT - M - v[0], ET - v[1])
            bind = min(ms)
            if abs(bind) < 0.05:
                print(f"  k {k[0]:g} ph {k[1]:.0f} CFR {k[2]} bo {k[3]:.0f} @ {k[4]:.0f} {nm}: ACLR {v[0]:.2f} ({ms[0]:+.2f}) EVM {v[1]:.2f} ({ms[1]:+.2f})")
