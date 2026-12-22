import sys
sys.path.insert(0, "examples")
import _common
from arraytx import ArraySim
for os_ in (4, 16):
    _common.STUDY_OS = os_
    for th in (60.0, 30.0):
        cfg = _common.study_config("configs/fr2_4el_survey.yaml")
        cfg.element.pa.load_pull.enabled = True
        cfg.element.pa.backoff_db = 0.0
        cfg.sim.cfr_papr_db = 6.5
        sim = ArraySim(cfg)
        for dpd in ("none", "per_element"):
            r = sim.run(th, dpd, conducted_diagnostics=False)
            b = r.beam
            print(f"os {os_:2d} beam {th:.0f} {dpd:12s} ACLR1 {b.aclr1_db:.3f} EVM {b.evm_db:.3f} eta {100 * r.info['efficiency']['eta_array_loaded']:.3f}", flush=True)
            del r
