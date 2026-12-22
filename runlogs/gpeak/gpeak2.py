"""os 16, 4 x 1 polar, no DPD, load pull on, gamma_max 1.0, 60 deg: where inside a clock update do the element's own
output y_k and the leak r_k change, and where does the |Gamma| tail sit?"""
import sys
import numpy as np
sys.path.insert(0, "examples")
import _common
import arraytx.sim as S
from arraytx.sim import ArraySim
keep = {}
orig = S.active_reflection
def spy(ys, rs, floors, gmax):
    g = orig(ys, rs, floors, gmax)
    keep.update(g=g, ys=ys, rs=rs, fl=np.asarray(floors).reshape(-1, 1))
    return g
S.active_reflection = spy
cfg = _common.study_config("configs/fr2_4el_survey.yaml", "polar")
cfg.element.pa.load_pull.enabled = True
cfg.element.pa.load_pull.gamma_max = 1.0
sim = ArraySim(cfg)
sim.run(60.0, "none", conducted_diagnostics=False)
g, ys, rs, fl = np.abs(keep["g"]), keep["ys"], keep["rs"], keep["fl"]
leak = rs - ys
rms = lambda x: float(np.sqrt(np.mean(np.abs(x) ** 2)))
dy, dl = np.diff(ys, axis=1, prepend=ys[:, :1]), np.diff(leak, axis=1, prepend=leak[:, :1])
print("rms |y|", rms(ys), " rms |leak|", rms(leak))
for p in range(4):
    live = np.abs(ys[:, p::4]) > fl
    print(f"phase {p}: rms step of y {rms(dy[:, p::4]) / rms(ys):.4f} x rms y   rms step of leak {rms(dl[:, p::4]) / rms(leak):.4f} x rms leak   "
          f"|Gamma| mean {g[:, p::4][live].mean():.4f}  rms {np.sqrt((g[:, p::4][live] ** 2).mean()):.4f}  p99.9 {np.quantile(g[:, p::4][live], 0.999):.3f}  max {g[:, p::4][live].max():.3f}")
