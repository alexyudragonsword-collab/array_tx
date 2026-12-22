"""Why does max |Gamma| move with the grid?  4 x 1 polar, no DPD, load pull on, gamma_max 1.0 (no clip), full burst.
For os 4 and os 16: max and upper percentiles of |Gamma| over the live samples; on os 16 the same split by
the sample's position inside one clock update (4 grid samples per update), and |y| / floor where the max sits."""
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
    keep["g"], keep["ys"], keep["floors"] = g, ys, np.asarray(floors).reshape(-1, 1)
    return g
S.active_reflection = spy
for os_ in (4, 16):
    _common.STUDY_OS = os_
    cfg = _common.study_config("configs/fr2_4el_survey.yaml", "polar")
    cfg.element.pa.load_pull.enabled = True
    cfg.element.pa.load_pull.gamma_max = 1.0
    sim = ArraySim(cfg)
    hold = os_ // 4
    for th in (0.0, 30.0, 60.0):
        r = sim.run(th, "none", conducted_diagnostics=False)
        g, ys, fl = np.abs(keep["g"]), np.abs(keep["ys"]), keep["floors"]
        live = ys > fl
        gl = g[live]
        k, n = np.unravel_index(np.argmax(np.where(live, g, 0)), g.shape)
        print(f"os {os_:2d} {th:4.0f} deg: max {g.max():.3f} (element {k}, |y|/floor {ys[k, n] / fl[k, 0]:.2f})  "
              f"p99.99 {np.quantile(gl, 0.9999):.3f}  p99.9 {np.quantile(gl, 0.999):.3f}  p99 {np.quantile(gl, 0.99):.3f}  "
              f"median {np.median(gl):.3f}  frac >0.4 {100 * np.mean(gl > 0.4):.4f} %  live {100 * live.mean():.2f} %  "
              f"info max {max(r.info['load_pull']['abs_gamma_max']):.3f}", flush=True)
        if hold > 1:
            for p in range(hold):
                gp, lp = g[:, p::hold], live[:, p::hold]
                print(f"        update phase {p}: max {np.where(lp, gp, 0).max():.3f}  p99.9 {np.quantile(gp[lp], 0.999):.3f}  live {100 * lp.mean():.2f} %")
            # samples near the floor: |y| within 2 x floor
            near = live & (ys < 2 * fl)
            print(f"        max over samples with |y| > 2 x floor: {np.where(live & ~near, g, 0).max():.3f};  with floor < |y| < 2 x floor: {np.where(near, g, 0).max():.3f} ({100 * near.mean():.3f} % of samples)")
        else:
            near = live & (ys < 2 * fl)
            print(f"        max over samples with |y| > 2 x floor: {np.where(live & ~near, g, 0).max():.3f};  with floor < |y| < 2 x floor: {np.where(near, g, 0).max():.3f} ({100 * near.mean():.3f} % of samples)")
