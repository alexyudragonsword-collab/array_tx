"""ex23 — which ILA pass should the joint DPD keep? (array_tx#8; cairn/ila-pass-choice.md)

``dpd._joint_ila`` runs a fixed ``dpd.n_iterations`` passes (default 2) and
ships the last one.  On 2026-11-17 the FR2 4 x 1 case at 30 deg showed pass 2
buying 0.14 dB of EVM with about 2 dB of ACLR2 and sidelobe ACLR1, and pass 3
diverging.  PA_DPD's own ``ILAPredistorter.fit`` now keeps the best pass by
the training-signal NMSE (1 dB tolerance); arraytx's loop does not, and an
NMSE reads mostly the in-band error.  This example lays the passes out and
asks what each way of choosing one would keep, and what it would give up.

The table: pass 1 .. 4 (every predistorter on the same pass) x scheme
(per-element, array; load modulation off and on) x direction (beam, highest
sidelobe) x case; each cell EVM, ACLR1, ACLR2, all OTA.

Cases
  A  beam 30 deg, the config as it is, noise off: the 2026-11-17 case.
  B  the same with noise on -- what every example actually runs (sim.noise
     defaults on), and the NMSE's floor is then the noise.
  C  the case picked as most likely to say the OPPOSITE (a later pass is
     better on the spectrum too): beam 60 deg, CFR 6.5 dB, 3 dB output
     backoff, noise off -- an operating point ex16-ex21's design tables
     pick.  Reason, written before running it: PA_DPD's record (its ila.py)
     is that iterating helps away from saturation (drive 0.14: EVM -63.5 ->
     -67.2 dB) and diverges near it, because the first predistorter asks
     for peaks the PA cannot deliver.  At backoff 0 the undistorted peak
     sits AT the DPA's full scale, so any expansion is clipped; 3 dB of
     headroom is what lets a second pass act on a peak it can reach.

Ways of choosing (the walk is PA_DPD's for all keep-best rules: go pass by
pass; a pass worse than the best so far by more than the tolerance on any
watched reading ends the walk and the last kept pass stays; otherwise the
newest pass is kept; upper bound 4 passes, and 2 shown beside it):
  fixed 2     today: the model of pass 2.
  NMSE        PA_DPD's rule on what each predistorter observes in training
              (per-element: its own PA output; array: the far field at the
              beam), NMSE of the observation against G x; each predistorter
              walks on its own, so elements may keep different passes.
  spectrum,   the same walk on ACLR1 and ACLR2 of that same observation --
  observed    what ``_joint_ila`` could compute from what it already has.
  spectrum,   the walk on the OTA beam ACLR2 and sidelobe ACLR1 (the issue's own
  OTA         wording): one pass for the whole array; it needs the far field
              at the sidelobe too, which no scheme observes in training.

Pre-registered, written into this file and committed before its first run
(2026-12-05).  Seen before that: case A, passes 1-3, beam ACLR1 / ACLR2 /
EVM and sidelobe ACLR1 (the then ROADMAP B11).  Nothing else.
  - NMSE tolerance 1.0 dB: PA_DPD's ``keep_best_tol_db``, taken as it is.
  - spectrum tolerance 0.3 dB on each watched ACLR: the ACLR tolerance ex22
    fixed on 2026-11-13, before this question existed.
  - a choice "gives up" a reading when the pass it keeps is worse than the
    best of passes 1-4 for that reading by more than 0.3 dB (ACLR) or
    0.1 dB (EVM) -- ex22's tolerances again.
Added after the first full run, as a reference row only (it is the table's
pass-1 line read as a rule): "fixed 1".

POST HOC (Part 5; not pre-registered, written after the tables above were
read): the first run showed that no pass wins ACLR1 and ACLR2 together
with the noise on, so WHICH reading the spectrum walk watches decides
what it keeps.  Part 5 walks the same observation watching ACLR1 alone,
ACLR2 alone, and the worse of the two, same 0.3 dB.  It is there to show
what the choice of reading does, not to pick a winner on these 12 cells.

POST HOC (Part 6; added after case B's pass-2 ACLR1 gain failed to show at
the 2-symbol test size): seeds 1-4 x burst length x noise, passes 1-3, beam
ACLR1 / ACLR2 -- how much of cases A and B is the one seed and burst the
tables above ran.

Outcome (2026-12-05, the user's call): the default stays at the fixed two
passes; cairn/ila-pass-choice.md has the reasons and the numbers.
"""
import copy

import numpy as np

from _common import banner, done, plt, smoke, study_config
from arraytx import ArraySim
from arraytx.dpd import predistort_drives, train
from arraytx.metrics import NFFT, ota_metrics
from arraytx.report import table
from arraytx.vendor.polartx.metrics.aclr_ext import aclr_multi

CFG = "configs/fr2_4el_survey.yaml"
# ------------------------------------------------- written before the run
TOL_NMSE_DB = 1.0
TOL_SPECTRUM_DB = 0.3
GIVES_UP = {"EVM": 0.1, "ACLR1": 0.3, "ACLR2": 0.3, "SL ACLR1": 0.3, "SL ACLR2": 0.3, "SL EVM": 0.1}
PASSES = (1, 2, 3) if smoke() else (1, 2, 3, 4)
N_SYMBOLS = 2 if smoke() else None


def case_c(cfg):
    cfg.sim.cfr_papr_db = 6.5
    cfg.element.pa.backoff_db = 3.0


CASES = {"A  30 deg, noise off": (30.0, False, None),
         "B  30 deg, noise on": (30.0, True, None),
         "C  60 deg, CFR 6.5, backoff 3 dB, noise off": (60.0, False, case_c)}
VARIANTS = [("per_element", False), ("array", False), ("per_element", True), ("array", True)]
if smoke():
    CASES = {k: v for k, v in list(CASES.items())[:1]}
    VARIANTS = VARIANTS[:2]


#: Part 5, post hoc: the observed-spectrum walk watching one reading instead of both
POST_HOC = {"post hoc: observed ACLR1": lambda a1, a2: (a1,),
            "post hoc: observed ACLR2": lambda a1, a2: (a2,),
            "post hoc: observed worse of the two": lambda a1, a2: (max(a1, a2),)}


class Passes:
    """What every ILA pass of every predistorter observed and fitted
    (``dpd.train``'s observer): the model of pass r, and for the output of
    model r (seen at the start of pass r + 1) its NMSE against G x and its
    ACLR1 / ACLR2.  Index 0 is the undistorted drive."""

    def __init__(self, fs_clock, bw):
        self.fs, self.bw = fs_clock, bw
        self.models, self.nmse, self.aclr1, self.aclr2 = {}, {}, {}, {}

    def __call__(self, label, it, xs, ys, gains, model):
        err = sum(float(np.sum(np.abs(y - g * x) ** 2)) for x, y, g in zip(xs, ys, gains))
        ref = sum(float(np.sum(np.abs(g * x) ** 2)) for x, g in zip(xs, gains))
        self.nmse.setdefault(label, []).append(10 * np.log10(max(err / ref, 1e-300)))
        a1, a2 = [], []
        for y in ys:
            a = aclr_multi(y, self.fs, self.bw, offsets=(1, 2), nfft=NFFT)
            a1.append(max(a["aclr1_lower_dbc"], a["aclr1_upper_dbc"]))
            a2.append(max(a["aclr2_lower_dbc"], a["aclr2_upper_dbc"]))
        self.aclr1.setdefault(label, []).append(max(a1))
        self.aclr2.setdefault(label, []).append(max(a2))
        self.models.setdefault(label, [None]).append(model)


def walk(readings, tol, bound):
    """PA_DPD's keep-best walk over passes 1 .. bound: ``readings[r]`` is a
    tuple of lower-is-better numbers for pass r.  A pass more than ``tol``
    worse than the best so far on any of them ends the walk."""
    best, kept = list(readings[1]), 1
    for r in range(2, bound + 1):
        if any(v > b + tol for v, b in zip(readings[r], best)):
            break
        best, kept = [min(v, b) for v, b in zip(readings[r], best)], r
    return kept


def bank_on(bank, rec, passes):
    """``bank`` with each predistorter on its own pass (``passes``: label -> r)."""
    out = copy.deepcopy(bank)
    if out.scheme == "per_element":
        for k, d in enumerate(out.per_element):
            d.dpd_model = rec.models[k][passes[k]]
    else:
        out.array.dpd_model = rec.models["array"][passes["array"]]
    return out


def read(sim, bank, theta, sl):
    drives = predistort_drives(bank, sim.x, sim.geom, theta, sim.fs, sim.cfg.beam.steering)
    _, _, rs = sim.radiate(drives)
    b = ota_metrics(sim.far_field(rs, theta), sim.wf, theta, "beam", with_sem=False)
    s = ota_metrics(sim.far_field(rs, sl), sim.wf, sl, "sidelobe", with_sem=False)
    return {"EVM": b.evm_db, "ACLR1": b.aclr1_db, "ACLR2": b.aclr2_db,
            "SL EVM": s.evm_db, "SL ACLR1": s.aclr1_db, "SL ACLR2": s.aclr2_db}


def study(case, theta, noise, tweak, scheme, load_pull):
    cfg = study_config(CFG)
    cfg.sim.noise = noise
    cfg.element.pa.load_pull.enabled = load_pull
    cfg.dpd.n_iterations = PASSES[-1] + 1          # one pass more: it observes the last model
    if tweak is not None:
        tweak(cfg)
    sim = ArraySim(cfg, n_symbols=N_SYMBOLS)
    rec = Passes(sim.fs / sim.hold, sim.wf.bw)
    bank = train(cfg, scheme, elements=sim.elements, x=sim.x, wf=sim.wf, geom=sim.geom, coupling=sim.coupling,
                 theta0_deg=theta, radiate=sim.radiate, observer=rec)
    labels = list(rec.models)
    sl = sim.sidelobe_direction(theta)
    cache = {}

    def at(passes):
        key = tuple(passes[lab] for lab in labels)
        if key not in cache:
            cache[key] = read(sim, bank_on(bank, rec, passes), theta, sl)
        return cache[key]

    grid = {r: at({lab: r for lab in labels}) for r in PASSES}
    picks = {}
    for bound in sorted({2, PASSES[-1]}):
        picks[("fixed 1", bound)] = {lab: 1 for lab in labels}
        picks[("fixed 2", bound)] = {lab: 2 for lab in labels}
        picks[("NMSE", bound)] = {lab: walk({r: (rec.nmse[lab][r],) for r in PASSES}, TOL_NMSE_DB, bound) for lab in labels}
        picks[("spectrum, observed", bound)] = {
            lab: walk({r: (rec.aclr1[lab][r], rec.aclr2[lab][r]) for r in PASSES}, TOL_SPECTRUM_DB, bound) for lab in labels}
        ota = walk({r: (grid[r]["ACLR2"], grid[r]["SL ACLR1"]) for r in PASSES}, TOL_SPECTRUM_DB, bound)
        picks[("spectrum, OTA", bound)] = {lab: ota for lab in labels}
        for tag, pick in POST_HOC.items():
            picks[(tag, bound)] = {lab: walk({r: pick(rec.aclr1[lab][r], rec.aclr2[lab][r]) for r in PASSES},
                                             TOL_SPECTRUM_DB, bound) for lab in labels}
    best = {m: min(grid[r][m] for r in PASSES) for m in GIVES_UP}
    name = f"{scheme}{' + load pull' if load_pull else ''}"
    rows_grid = [{"case": case[:1], "scheme": name, "pass": r, **grid[r],
                  "train NMSE": " ".join(f"{rec.nmse[lab][r]:.1f}" for lab in labels),
                  "obs ACLR1": " ".join(f"{rec.aclr1[lab][r]:.1f}" for lab in labels),
                  "obs ACLR2": " ".join(f"{rec.aclr2[lab][r]:.1f}" for lab in labels)} for r in PASSES]
    rows_pick = []
    for (crit, bound), p in picks.items():
        got = at(p)
        rec_ = {"case": case[:1], "scheme": name, "rule": crit, "bound": bound,
                "keeps": "/".join(str(p[lab]) for lab in labels)}
        for m in GIVES_UP:
            rec_[m] = got[m]
            rec_[f"d {m}"] = got[m] - best[m]
        rec_["gives up"] = ", ".join(m for m in GIVES_UP if got[m] - best[m] > GIVES_UP[m]) or "-"
        rows_pick.append(rec_)
    return sim, rows_grid, rows_pick


s0 = ArraySim(study_config(CFG), n_symbols=N_SYMBOLS)
t0 = banner("ex23  which ILA pass should the joint DPD keep? fixed 2, NMSE keep-best, spectrum keep-best (cairn/ila-pass-choice.md)", s0)
print(f"  passes {PASSES[0]}-{PASSES[-1]}; tolerances (pre-registered): NMSE {TOL_NMSE_DB} dB, spectrum {TOL_SPECTRUM_DB} dB; "
      "gives up: " + ", ".join(f"{m} > {v}" for m, v in GIVES_UP.items()) + " dB worse than the best pass")

grid_rows, pick_rows = [], []
for case, (theta, noise, tweak) in CASES.items():
    print(f"\ncase {case}")
    for scheme, lp in VARIANTS:
        sim, g, p = study(case, theta, noise, tweak, scheme, lp)
        grid_rows += g
        pick_rows += p
        print(f"  {g[0]['scheme']:26s} " + "  ".join(
            f"pass {r['pass']}: ACLR2 {r['ACLR2']:.2f} SL1 {r['SL ACLR1']:.2f} EVM {r['EVM']:.2f}" for r in g), flush=True)

print("\nPart 1 — the passes (OTA; the training readings are per predistorter: element 0..3, or the array's one):")
print(table(grid_rows))

last = PASSES[-1]
print(f"\nPart 2 — what each rule keeps (upper bound {last} passes) and what it gives up against the best pass per reading:")
cols = ["case", "scheme", "rule", "keeps", "EVM", "ACLR1", "ACLR2", "SL ACLR1", "d EVM", "d ACLR1", "d ACLR2", "d SL ACLR1", "gives up"]
print(table([r for r in pick_rows if r["bound"] == last and r["rule"] not in POST_HOC], cols))
print("\nPart 3 — the same with the walk bounded at 2 passes (dpd.n_iterations as it is today, read as an upper bound):")
print(table([r for r in pick_rows if r["bound"] == 2 and r["rule"] not in POST_HOC], cols))

print("\nPart 4 — per rule over every case and scheme: the worst it gives up, and in how many of the cells")
rules = ("fixed 1", "fixed 2", "NMSE", "spectrum, observed", "spectrum, OTA")
summary = []
for bound in sorted({2, last}):
    for rule in rules:
        rr = [r for r in pick_rows if r["rule"] == rule and r["bound"] == bound]
        rec = {"rule": rule, "bound": bound, "cells": len(rr), "cells giving up": sum(r["gives up"] != "-" for r in rr)}
        for m in ("EVM", "ACLR1", "ACLR2", "SL ACLR1"):
            rec[f"worst d {m}"] = max(r[f"d {m}"] for r in rr)
        summary.append(rec)
print(table(summary))

print("\nPart 5 — POST HOC, not pre-registered: the observed-spectrum walk watching one reading (same 0.3 dB)")
print(table([r for r in pick_rows if r["bound"] == 2 and r["rule"] in POST_HOC], cols))
summary5 = []
for bound in sorted({2, last}):
    for rule in POST_HOC:
        rr = [r for r in pick_rows if r["rule"] == rule and r["bound"] == bound]
        rec = {"rule": rule, "bound": bound, "cells": len(rr), "cells giving up": sum(r["gives up"] != "-" for r in rr)}
        for m in ("EVM", "ACLR1", "ACLR2", "SL ACLR1"):
            rec[f"worst d {m}"] = max(r[f"d {m}"] for r in rr)
        summary5.append(rec)
print(table(summary5))

print("\nPart 6 — POST HOC: pass 2 - pass 1 and pass 3 - pass 2 at the beam, over seeds and burst lengths (30 deg)")
SEEDS = (1,) if smoke() else (1, 2, 3, 4)
BURSTS = (2,) if smoke() else (4, 8, 16)
rows6 = []
for noise in (False, True):
    for nsym in BURSTS:
        for scheme in ("per_element", "array")[:1 if smoke() else 2]:
            d = {"ACLR1 2-1": [], "ACLR2 2-1": [], "ACLR1 3-2": [], "ACLR2 3-2": [], "ACLR1 pass 1": [], "ACLR1 pass 2": []}
            for seed in SEEDS:
                got = []
                for n in (1, 2, 3):
                    cfg = study_config(CFG)
                    cfg.seed, cfg.sim.noise, cfg.dpd.n_iterations = seed, noise, n
                    r = ArraySim(cfg, n_symbols=nsym).run(30.0, scheme, conducted_diagnostics=False)
                    got.append((r.beam.aclr1_db, r.beam.aclr2_db))
                d["ACLR1 2-1"].append(got[1][0] - got[0][0])
                d["ACLR2 2-1"].append(got[1][1] - got[0][1])
                d["ACLR1 3-2"].append(got[2][0] - got[1][0])
                d["ACLR2 3-2"].append(got[2][1] - got[1][1])
                d["ACLR1 pass 1"].append(got[0][0])
                d["ACLR1 pass 2"].append(got[1][0])
            rec = {"noise": "on" if noise else "off", "symbols": nsym, "scheme": scheme, "seeds": len(SEEDS)}
            for k in ("ACLR1 2-1", "ACLR2 2-1", "ACLR1 3-2", "ACLR2 3-2"):
                rec[f"{k} mean"] = float(np.mean(d[k]))
                rec[f"{k} range"] = f"{min(d[k]):+.2f}..{max(d[k]):+.2f}"
            rec["worst ACLR1 pass 1"] = max(d["ACLR1 pass 1"])
            rec["worst ACLR1 pass 2"] = max(d["ACLR1 pass 2"])
            rows6.append(rec)
            print(f"  noise {rec['noise']:3s} {nsym:2d} symbols {scheme:12s}: ACLR1 2-1 {rec['ACLR1 2-1 mean']:+.2f} ({rec['ACLR1 2-1 range']}), "
                  f"ACLR2 2-1 {rec['ACLR2 2-1 mean']:+.2f} ({rec['ACLR2 2-1 range']}), ACLR2 3-2 {rec['ACLR2 3-2 mean']:+.2f}", flush=True)
print(table(rows6))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
cols_ = ("#2a78d6", "#d6652a", "#5a9e3c", "#8a5ac8")
for (case, _), ls in zip(CASES.items(), ("-", ":", "--")):
    for (scheme, lp), col in zip(VARIANTS, cols_):
        name = f"{scheme}{' + load pull' if lp else ''}"
        rr = [r for r in grid_rows if r["case"] == case[:1] and r["scheme"] == name]
        for a, m in zip(ax, ("ACLR2", "SL ACLR1")):
            a.plot([r["pass"] for r in rr], [r[m] - rr[0][m] for r in rr], "o" + ls, color=col, ms=4,
                   label=f"{case[:1]}: {name}")
for a, m in zip(ax, ("beam ACLR2", "sidelobe ACLR1")):
    a.axhspan(-TOL_SPECTRUM_DB, TOL_SPECTRUM_DB, color="#eef4fb", zorder=0)
    a.set_xticks(PASSES)
    a.set(xlabel="ILA pass kept", ylabel=f"{m} - its pass-1 value [dB]",
          title=f"{m} against the pass" + (" (smoke)" if smoke() else ""))
ax[0].legend(fontsize=6, ncol=2)
done(t0, fig, "ex23_ila_round_criterion.png")
