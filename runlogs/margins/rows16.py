"""Dump the design-sweep rows in a resume directory: one line per (case, CFR, backoff, angle)."""
import glob, pickle, sys, math
d = sys.argv[1]
out = []
for p in glob.glob(d + "/*.pkl"):
    with open(p, "rb") as f:
        name, value = pickle.load(f)
    kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf})
    if kind != "design_sweep":
        continue
    lp = cfg["element"]["pa"]["load_pull"]
    out.append((cfg, key, value))
print(len(out), "design-sweep points")
if out:
    cfg = out[0][0]
    def walk(a, b, pre=""):
        for k in a:
            if isinstance(a[k], dict):
                yield from walk(a[k], b[k], pre + k + ".")
            elif repr(a[k]) != repr(b[k]):
                yield pre + k
    keys = sorted({k for c, _, _ in out for k in walk(cfg, c)})
    print("config keys that differ between points:", keys)
def get(c, dotted):
    for k in dotted.split("."):
        c = c[k]
    return c
print("case = (kappa, phase); rows: CFR bo | per angle ACLR1/EVM")
for c, key, rows in sorted(out, key=lambda t: (-get(t[0], "element.pa.load_pull.kappa_amam"), repr(get(t[0], "coupling.survey.c1_deg_at_f0")), -t[0]["sim"]["cfr_papr_db"], t[0]["element"]["pa"]["backoff_db"])):
    ph = get(c, "coupling.survey.c1_deg_at_f0")
    ph = ph.get("value", ph) if isinstance(ph, dict) else ph
    print(f"k {get(c, 'element.pa.load_pull.kappa_amam'):g} ph {ph!s:>6} CFR {c['sim']['cfr_papr_db']:.1f} bo {c['element']['pa']['backoff_db']:.0f} | " +
          "  ".join(f"{r['beam deg']:.0f}: {r['ACLR1']:.2f}/{r['EVM']:.2f}" for r in rows))
