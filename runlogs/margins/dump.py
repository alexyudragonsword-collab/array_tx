"""Dump every cached design-sweep row of a resume directory as one line:
array nsym scale phase c1y kappa CFR bo angle ACLR1 EVM eta"""
import glob, pickle, sys, math
import numpy as np
seen = {}
for p in glob.glob(sys.argv[1] + "/*.pkl"):
    name, value = pickle.load(open(p, "rb"))
    kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf, "np": np, "array": np.array})
    if kind != "design_sweep" or smoke:
        continue
    c, lp = cfg["coupling"], cfg["element"]["pa"]["load_pull"]
    for r in value:
        k = (key[1], key[0], c.get("scale_db", 0.0), c["survey"]["c1_deg_at_f0"], c["survey"].get("c1y_rel_db", 0.0), lp["kappa_amam"],
             r["CFR dB"], r["backoff dB"], r["beam deg"])
        seen[k] = r
for k in sorted(seen, key=lambda k: tuple(str(x) if x is None else x for x in k)):
    r = seen[k]
    print(f"{k[0]} nsym={k[1]} scale={k[2]:+.1f} phase={k[3]:.0f} c1y={k[4]:+.0f} kappa={k[5]} CFR={k[6]} bo={k[7]:.0f} ang={k[8]:g}  ACLR1 {r['ACLR1']:.2f} EVM {r['EVM']:.2f} eta {r['eta %']:.2f}")
