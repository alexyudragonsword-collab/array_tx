import sys
sys.path.insert(0, "src")
from arraytx import ArraySim
from arraytx.config import load_config
for os_ in (4, 16):
    for noise in (False, True):
        c = load_config("configs/fr2_4el_survey.yaml"); c.sim.oversampling = os_
        c.element.errors.enabled = False; c.element.pa.amam = "ideal"; c.element.pa.ampm_deg_at_fs = 0.0; c.sim.noise = noise
        r = ArraySim(c, n_symbols=8).run(30.0, "none", conducted_diagnostics=False)
        print(f"ROW os {os_} ideal PA (amam ideal, AM-PM 0), noise {'on' if noise else 'off'}, no DPD | {r.beam.evm_db:.3f} {r.beam.aclr1_db:.3f} {r.beam.aclr2_db:.3f}", flush=True)
