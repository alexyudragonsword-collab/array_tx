"""Re-measure the two hand-measured sections of cairn/fr2-floor-lo.md (decomposition, GMP default) on one grid.
Usage (from a worktree root): python floor.py <os>   -> lines 'ROW <name> | EVM ACLR1 ACLR2'"""
import sys
sys.path.insert(0, "src")
from arraytx import ArraySim
from arraytx.config import load_config
os_ = int(sys.argv[1])
def cfg0():
    c = load_config("configs/fr2_4el_survey.yaml"); c.sim.oversampling = os_; return c
def run(name, c, scheme):
    r = ArraySim(c, n_symbols=8).run(30.0, scheme, conducted_diagnostics=False)
    print(f"ROW {name} | {r.beam.evm_db:.3f} {r.beam.aclr1_db:.3f} {r.beam.aclr2_db:.3f}", flush=True)
# decomposition: element errors off
for name, amam, noise, scheme in [("ideal PA, noise off, no DPD", "ideal", False, "none"), ("ideal PA, noise on, no DPD", "ideal", True, "none"),
                                  ("Rapp, noise off, no DPD", "rapp", False, "none"), ("Rapp, noise off, array DPD", "rapp", False, "array"),
                                  ("Rapp, noise on, array DPD", "rapp", True, "array"), ("Rapp, noise on, per-element DPD", "rapp", True, "per_element")]:
    c = cfg0(); c.element.errors.enabled = False; c.element.pa.amam = amam; c.sim.noise = noise
    run("decomp: " + name, c, scheme)
# GMP sweep: config as shipped (errors on, noise on), array DPD
run("gmp: no DPD", cfg0(), "none")
for order in (3, 5, 7, 9):
    for mem in (1, 3, 5):
        if mem > 1 and order not in (5, 9):
            continue
        c = cfg0(); c.dpd.gmp.order = order; c.dpd.gmp.memory_depth = mem
        run(f"gmp: order {order} memory {mem}", c, "array")
