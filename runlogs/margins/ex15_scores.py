import glob, pickle, sys, math
import numpy as np
out={}; ret={}
for p in glob.glob(sys.argv[1]+"/*.pkl"):
    name, value = pickle.load(open(p,"rb"))
    if not (name.startswith("('score'") or name.startswith("('retrain'")): continue
    kind, cfg, key, smoke = eval(name, {"nan": math.nan, "inf": math.inf, "np": np, "array": np.array})
    if cfg["array"]["n_elements"]!=8 or smoke: continue
    if kind=="retrain": ret[key[1]]=value[1]
    else: out[key[1]]=value
print(len(ret),"retrained;",len(out),"scores")
for k in sorted(out, key=lambda k:(k[2],k[0],k[1])):
    lo,hi,th=k[:3]
    if th in (55.0,57.5,52.5,37.5,40.0,47.5) and len(k)>3 and len(k[3])==1:
        print(f"  th {th:5.1f} bracket {lo:5.1f}-{hi:5.1f} w {k[3][0]:.3f}: {out[k]:.2f}  loss {out[k]-ret[th]:+.2f}")
