import glob, pickle, math, sys
def load(d):
    out = {}
    for p in glob.glob(d + "/*.pkl"):
        name, value = pickle.load(open(p, "rb"))
        kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf})
        if kind != "design_sweep": continue
        ph = cfg["coupling"]["survey"]["c1_deg_at_f0"]
        k = cfg["element"]["pa"]["load_pull"]["kappa_amam"]
        for r in value:
            out[(k, ph, r["CFR dB"], r["backoff dB"], r["beam deg"])] = r
    return out
a, b = load("resume_os4"), load("resume_os16")
keys = sorted(set(a) & set(b)); print(len(keys))
for q in ("ACLR1", "EVM", "eta %"):
    d = sorted((b[k][q] - a[k][q], k, a[k][q], b[k][q]) for k in keys)
    print(q, "min", d[0], "max", d[-1])
    if q == "eta %":
        print("  |d| > 0.1:", [(k, round(x, 3)) for x, k, *_ in d if abs(x) > 0.1])
        print("  |d| > 0.05:", len([1 for x, *_ in d if abs(x) > 0.05]))
