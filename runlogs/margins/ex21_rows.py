"""ex21's design-sweep rows (ACLR1 / EVM per angle) on one grid: python ex21_rows.py <os>.
Run from the b2 worktree; with os 16 and ARRAYTX_RESUME it reads the campaign's cache."""
import os, sys
sys.path.insert(0, "examples")
os.environ.setdefault("MPLBACKEND", "Agg")
import _common
_common.STUDY_OS = int(sys.argv[1])
CFG = "configs/fr2_4el_survey.yaml"
ANGLES = [0.0, 15.0, 30.0, 45.0, 60.0]
def case(kappa, ph):
    def tweak(cfg):
        cfg.element.pa.load_pull.kappa_amam = kappa
        cfg.element.pa.load_pull.kappa_ampm = kappa
        cfg.coupling.survey.c1_deg_at_f0 = ph
    return tweak
for k in (1.0, 0.5):
    for ph in (180.0, 90.0, 0.0):
        rows = _common.design_sweep(CFG, ANGLES, [0.0, 1.0, 2.0], [7.5, 6.5], label="4 x 1", tweak=case(k, ph))
        for i in range(0, len(rows), 5):
            r = rows[i:i + 5]
            print(f"ROW k {k:g} ph {ph:.0f} CFR {r[0]['CFR dB']:.1f} bo {r[0]['backoff dB']:.0f} | " +
                  "  ".join(f"{x['beam deg']:.0f}: {x['ACLR1']:.2f}/{x['EVM']:.2f}" for x in r), flush=True)
