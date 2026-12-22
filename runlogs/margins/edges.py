"""Design tables with margins from a resume directory (design-sweep points).
For each case (config minus CFR / backoff, plus label / n_symbols / angles): per angle the most efficient setting
that meets ACLR1 + margin <= -45 and EVM <= -25, its margins, and whether the pick is an edge:
  edge = the pick meets by < 0.05 dB on its binding quantity, or a more efficient setting misses by < 0.05 dB.
Usage: edges.py <resume dir> [substring filter on the case description]"""
import glob, pickle, sys, math
import numpy as np
d = sys.argv[1]; filt = sys.argv[2] if len(sys.argv) > 2 else ""
import os
MARGIN = {"4 x 1": float(os.environ.get("M4", "0.30")), "8 x 8": float(os.environ.get("M8", "0.35"))}
AT, ET, EDGE = -45.0, -25.0, 0.05
pts = []
for p in glob.glob(d + "/*.pkl"):
    with open(p, "rb") as f:
        name, value = pickle.load(f)
    kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf, "np": np, "array": np.array})
    if kind != "design_sweep" or smoke:
        continue
    pts.append((cfg, key, value))
def flat(a, pre=""):
    for k, v in a.items():
        if isinstance(v, dict):
            yield from flat(v, pre + k + ".")
        else:
            yield pre + k, repr(v)
allflat = [dict(flat(c)) for c, _, _ in pts]
varying = sorted({k for f in allflat for k in f if any(g.get(k) != f[k] for g in allflat)})
casekeys = [k for k in varying if k not in ("sim.cfr_papr_db", "element.pa.backoff_db")]
cases = {}
for (cfg, key, rows), f in zip(pts, allflat):
    ck = (key[1], key[0], tuple(key[2]), tuple((k, f.get(k)) for k in casekeys))
    cases.setdefault(ck, []).extend(rows)
print(len(pts), "points,", len(cases), "cases; case keys:", casekeys)
def desc(ck):
    return f"{ck[0]} nsym {ck[1]} " + " ".join(f"{k.split('.')[-1]}={v}" for k, v in ck[3])
for ck in sorted(cases, key=desc):
    ds = desc(ck)
    if filt not in ds:
        continue
    rows = cases[ck]; m = MARGIN.get(ck[0], 0.30)
    print(f"\n== {ds}  ({len(rows)} rows, margin {m})")
    for th in ck[2]:
        rr = [r for r in rows if r["beam deg"] == th]
        mar = lambda r: min(AT - m - r["ACLR1"], ET - r["EVM"])
        ok = [r for r in rr if mar(r) >= 0]
        if not ok:
            print(f"  {th:5.1f}: nothing meets"); continue
        pick = max(ok, key=lambda r: r["eta %"])
        better = [r for r in rr if r["eta %"] > pick["eta %"]]
        near = [r for r in better if mar(r) > -EDGE]
        edge = mar(pick) < EDGE or bool(near)
        why = []
        if mar(pick) < EDGE:
            which = "ACLR" if AT - m - pick["ACLR1"] < ET - pick["EVM"] else "EVM"
            why.append(f"pick meets by {mar(pick):.3f} ({which})")
        for r in near:
            which = "ACLR" if AT - m - r["ACLR1"] < ET - r["EVM"] else "EVM"
            why.append(f"CFR {r['CFR dB']} bo {r['backoff dB']:.0f} (eta {r['eta %']:.2f}) misses by {-mar(r):.3f} ({which})")
        print(f"  {th:5.1f}: CFR {pick['CFR dB']} bo {pick['backoff dB']:.0f}  ACLR1 {pick['ACLR1']:.2f} EVM {pick['EVM']:.2f} eta {pick['eta %']:.2f}"
              f"  margins ACLR {AT - m - pick['ACLR1']:+.3f} EVM {ET - pick['EVM']:+.3f}" + ("   EDGE: " + "; ".join(why) if edge else ""))
