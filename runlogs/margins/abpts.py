"""Design-sweep points present in both resume directories, matched on the whole config (minus the grid) + label + angle:
distribution of os 16 - os 4 for ACLR1, EVM, efficiency, split by array."""
import glob, pickle, math, sys
import numpy as np
def flat(a, pre=""):
    for k, v in a.items():
        if isinstance(v, dict):
            yield from flat(v, pre + k + ".")
        else:
            yield pre + k, repr(v)
def load(d):
    out = {}
    for p in glob.glob(d + "/*.pkl"):
        name, value = pickle.load(open(p, "rb"))
        kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf, "np": np, "array": np.array})
        if kind != "design_sweep" or smoke:
            continue
        f = dict(flat(cfg)); f.pop("sim.oversampling", None)
        ck = (key[1], key[0], tuple(sorted(f.items())))
        for r in value:
            out[ck + (r["beam deg"],)] = (r, f)
    return out
a, b = load("resume_os4"), load("resume_os16")
keys = sorted(set(a) & set(b), key=repr)
print(len(a), len(b), "matched", len(keys))
show = int(sys.argv[1]) if len(sys.argv) > 1 else 3
for arr in ("4 x 1", "8 x 8"):
    kk = [k for k in keys if k[0] == arr]
    print(f"\n{arr}: {len(kk)} matched rows")
    for q in ("ACLR1", "EVM", "eta %"):
        d = sorted(((b[k][0][q] - a[k][0][q]), k) for k in kk)
        print(f"  {q:6s} min {d[0][0]:+.3f}  median {d[len(d)//2][0]:+.3f}  max {d[-1][0]:+.3f}")
        for x, k in d[:show] + d[-show:]:
            f = a[k][1]
            print(f"      {x:+.3f}  {a[k][0][q]:.2f} -> {b[k][0][q]:.2f}  ang {k[-1]:g} CFR {f.get('sim.cfr_papr_db')} bo {f.get('element.pa.backoff_db')} "
                  f"phase {f.get('coupling.survey.c1_deg_at_f0')} kappa {f.get('element.pa.load_pull.kappa_amam')} scale {f.get('coupling.survey.scale_db', '-')}")
    # rows where ACLR1 is not at the DPD floor on either grid
    lim = [k for k in kk if a[k][0]["ACLR1"] > -49.5 or b[k][0]["ACLR1"] > -49.5]
    out_aclr = [k for k in kk if not (-0.8 - 1e-9 <= b[k][0]["ACLR1"] - a[k][0]["ACLR1"] <= 0.0 + 1e-9)]
    out_eta = [k for k in kk if abs(b[k][0]["eta %"] - a[k][0]["eta %"]) > 0.1]
    out_evm = [k for k in kk if not (0.0 - 1e-9 <= b[k][0]["EVM"] - a[k][0]["EVM"] <= 0.6 + 1e-9)]
    print(f"  out of band: ACLR1 {len(out_aclr)}/{len(kk)}  EVM {len(out_evm)}/{len(kk)}  eta {len(out_eta)}/{len(kk)}")
