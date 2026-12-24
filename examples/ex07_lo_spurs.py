"""ex07 — the clock profile's discrete spurs: what reference and fractional
spurs do to the beam, at 28 GHz.

ex05 read the clock profiles' L(f) curves only.  Nine of the 18 bundled
profiles also carry a spurs: table (reference spurs at f_ref and its
harmonics, fractional spurs at the fractional offset); from this version
the element applies them as sinusoidal LO phase modulation at the carrier
(lo.ClockProfileLO.spurs_at_carrier: a = 2 * 10^(dbc/20) * fout/f0, start
phase from the lo_spurs seed stream).  The offsets are the profile's own:
the PLL is read as retuned to 28 GHz / N behind an integer multiplier
(arraytx.lo), and a retuned fractional-N loop would put its spurs
elsewhere -- that frequency plan is not in a profile.  Part 1: for each of
the nine, the spur table scaled to 28 GHz, the rms phase it adds, and the
OTA EVM / ACLR1 at the 30 deg beam with the spurs off and on, without and
with the array DPD.  Part 2: the small-angle estimate EVM_on = EVM_off (+)
20 log10(rms spur phase) against the measured change -- a spur inside the
subcarrier spacing (a slow phase wobble) and one far outside it (ICI) both
land there, because neither equaliser tracks a phase that moves within a
symbol.

With the profiles as exported from pll_simulator 59c3adf the loudest table
is -84 dBc at 28 GHz and no profile moves the EVM or the ACLR1 by more
than 0.02 dB: the tables are there, they do not matter.  Part 2 then
compares zero with zero and says so -- it does not test the estimate.  The
exports before 2026-12-16 had fractional spurs at -37 ... -43 dBc and an
EVM cost of 0.25 - 0.54 dB; that was a 1 % DTC gain-error allowance
pll_simulator has withdrawn (cairn/fr2-floor-lo.md).

Parts 3 - 5 test the estimate where it can be tested, with a SYNTHETIC
spur (_common.spur_probe): the curve of the cleanest bundled profile, value
for value, and a spur table that is a stimulus -- one spur, its level at
28 GHz and its offset the two sweep axes.  These are not the spurs of that
PLL or of any PLL.

  Part 3  level x offset, no DPD and array DPD: the measured change in EVM
          and ACLR1 against three estimates (_common.spur_estimates).
  Part 4  the slowest offset over several seeds: a spur with 1.6 cycles in
          the burst costs what its start phase makes it cost.
  Part 5  the level at which a spur costs 0.1 dB of EVM, per scheme, from
          the estimate -- then run at that level.

Written down BEFORE the first run of Parts 3 - 5 (and committed before it):

  tolerance   an estimate HOLDS at a point when |measured - predicted| is
              <= 0.1 dB for the EVM change and <= 0.3 dB for the ACLR1
              change -- ex22's tolerances, not new ones.  A point is a TEST
              only when the stimulus is loud enough to matter by the naive
              reading (>= 0.05 dB: 20 log10(rms) for EVM, one copy at the
              spur level for ACLR1); quieter points are listed, not scored.
  long_run    (ex07 Part 2's estimate) expected to hold at 480 kHz and
              10 MHz, and to FAIL at 23 kHz (too few cycles in the burst:
              the scalar equaliser takes part of it as the burst's phase)
              and at 100 / 400 MHz (it predicts the full cost, while 26 %
              / all of the shifted copies leave the occupied band).
  in_burst    expected to hold at every testable point without DPD.  With
              the array DPD the DPD is retrained with the spur present, so
              it is expected to hold too, less surely at -30 dBc.
  adjacent    expected: ACLR1 does not move below 10 MHz; at 400 MHz (one
              channel spacing) the copy lands whole in the adjacent channel
              and ACLR1 becomes ACLR1_off (+) the spur level; at 100 MHz
              the 70 MHz of the copy inside the measurement band, 7.1 dB
              below that.
  0.1 dB      from in_burst: the spur level is EVM_off - 19.3 dB (plus
              0.1 dB at 10 MHz for the copies' share); with the bundled
              curve's EVM_off of -29.84 / -35.17 dB (ex07 Part 1) that is
              about -49.1 dBc without DPD and -54.4 dBc with it.  (Written
              on the os 4 grid; on the examples' os 16 grid EVM_off is
              -29.76 / -34.88 dB and the levels are -49.0 / -54.1 dBc.)

How that turned out (full size; numbers in cairn/fr2-floor-lo.md):
long_run and the 0.1 dB level did what was expected.  adjacent did for
every copy; since the curve was re-exported at 59c3adf (2026-12-24) it
misses one point with the array DPD, 10 MHz at -30 dBc, by 0.39 dB --
not a copy (none reaches the adjacent channel from 10 MHz) but what the
DPD, retrained with the spur present, does to ACLR1.  That was 0.20 dB on
the d13e8d3 curve, the same -56 dBc in power: the old curve carried an
image of the sampled output near its 500 MHz reference, inside the
adjacent channel, which held the spurs-off ACLR1 2.8 dB higher.  in_burst
did NOT hold everywhere without DPD: it misses the 23 kHz spur by 0.13 dB
at -30 dBc.  What it leaves over there goes as the spur's peak phase, not
as its square -- the slow spur adds in amplitude with the slow LO phase
noise this burst already carries, so its cost is not a power sum.  The
table that shows this (under Part 4) was added after the first run.
"""
import os

import numpy as np

from _common import OUT, banner, done, plt, smoke, spur_estimates, spur_probe, study_config
from arraytx import ArraySim
from arraytx.lo import ClockProfileLO, list_bundled
from arraytx.report import table

THETA0 = 30.0
CFG = "configs/fr2_4el_survey.yaml"
SCHEMES = ("none",) if smoke() else ("none", "array")
TESTABLE_DB = 0.05         # a predicted EVM change below this cannot tell the estimate from "no effect"
# ---- the synthetic probe (Parts 3 - 5); tolerances and expectations are in the docstring, fixed before the first run
PROBE_BASE = "bench_dartizio23_adpllbb_500m_9p2515g"       # the cleanest bundled curve: a spur shows soonest
PROBE_OFFSETS_HZ = (23.04e3, 10e6, 400e6) if smoke() else (23.04e3, 480e3, 10e6, 100e6, 400e6)
PROBE_LEVELS_DBC = (-30.0,) if smoke() else (-30.0, -40.0, -50.0, -60.0)      # at 28 GHz, single sideband
PROBE_SEEDS = (1, 2) if smoke() else (1, 2, 3, 4)
EVM_TOL_DB, ACLR_TOL_DB = 0.1, 0.3                         # ex22's
SLOW_HZ, SLOW_DBC, TENTH_HZ = 23.04e3, -40.0, 10e6
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948", "#8a8a85"]


def sim_for(name, spurs_on):
    cfg = study_config(CFG)
    cfg.element.lo.clock_profile = f"bundled:{name}"
    cfg.element.lo.spurs = bool(spurs_on)
    return ArraySim(cfg)


def power_add_db(a_db, b_db):
    return 10 * np.log10(10 ** (a_db / 10) + 10 ** (b_db / 10))


def probe_sim(spurs, spurs_on, seed=None, tag="probe"):
    cfg = study_config(CFG)
    cfg.element.lo.clock_profile = spur_probe(PROBE_BASE, spurs, cfg.element.lo, 28e9, tag)
    cfg.element.lo.spurs = bool(spurs_on)
    if seed is not None:
        cfg.seed = int(seed)
    return ArraySim(cfg)


def fmt_hz(f):
    return f"{f / 1e6:g} MHz" if f >= 1e6 else f"{f / 1e3:g} kHz"


names = [n for n in list_bundled() if ClockProfileLO(f"bundled:{n}").spurs]
LO_CFG = study_config("configs/fr2_4el_survey.yaml").element.lo
names.sort(key=lambda n: -ClockProfileLO.from_config(LO_CFG, 28e9, f"bundled:{n}").spur_rms_rad())    # loudest first
if smoke():
    names = names[:3]
t0 = banner("ex07  clock-profile spurs at 28 GHz: EVM / ACLR with the spur table off and on", sim_for(names[0], True))
rows, spur_rows, store = [], [], {}
for name in names:
    s_off, s_on = sim_for(name, False), sim_for(name, True)
    lo = s_on.elements[0].tx.phasemod.cfg.lo_pn
    tab = lo.spurs_at_carrier()
    worst = max(tab, key=lambda fa: fa[1])
    rms = lo.spur_rms_rad()
    rec = {"LO": name.replace("bench_", ""), "f0 GHz": lo.f0_hz / 1e9, "xN": lo.multiply_by, "PLL GHz": lo.f_in_hz / 1e9,
           "+dB": 10 * np.log10(lo.scale),
           "spurs": len(tab), "worst kHz": worst[0] / 1e3, "worst dBc@28G": 20 * np.log10(worst[1] / 2),
           "rms mrad": 1e3 * rms, "pred dB": 20 * np.log10(rms) if rms > 0 else -np.inf}
    for sch in SCHEMES:
        r_off, r_on = s_off.run(THETA0, sch), s_on.run(THETA0, sch)
        rec[f"EVM off {sch}"] = r_off.beam.evm_db
        rec[f"EVM on {sch}"] = r_on.beam.evm_db
        rec[f"ACLR1 off {sch}"] = r_off.beam.aclr1_db
        rec[f"ACLR1 on {sch}"] = r_on.beam.aclr1_db
        store[(name, sch)] = (r_off.beam.evm_db, r_on.beam.evm_db, power_add_db(r_off.beam.evm_db, rec["pred dB"]))
    rows.append(rec)
    for f, a in tab:
        spur_rows.append({"LO": name.replace("bench_", ""), "offset kHz": f / 1e3, "dBc@f0": 20 * np.log10(a / 2) - 10 * np.log10(lo.scale),
                          "dBc@28G": 20 * np.log10(a / 2), "peak mrad": 1e3 * a})
    print(f"  {name:42s} {len(tab)} spurs, rms {1e3 * rms:6.2f} mrad: EVM none {rec['EVM off none']:7.2f} -> {rec['EVM on none']:7.2f}"
          + (f", DPD {rec['EVM off array']:7.2f} -> {rec['EVM on array']:7.2f}" if "array" in SCHEMES else ""), flush=True)

print("\nPart 1 — spur tables scaled to 28 GHz (dBc = single-sideband level; peak = phase deviation):")
print(table(spur_rows))
print(f"\nOTA at the {THETA0:.0f} deg beam, survey coupling, 4 elements; 'pred' = 20 log10(rms spur phase):")
print(table(rows))

print("\nPart 2 — small-angle estimate EVM_on = EVM_off (+) pred vs measured, in dB of change:")
for sch in SCHEMES:
    errs = []
    for name in names:
        off, on, pred = store[(name, sch)]
        errs.append((on - off) - (pred - off))
        print(f"  {sch:5s} {name:42s} measured {on - off:+5.2f}  predicted {pred - off:+5.2f}  (error {errs[-1]:+5.2f})")
    print(f"  {sch}: rms error of the estimate over {len(names)} profiles {np.sqrt(np.mean(np.square(errs))):.2f} dB")
    largest = max(store[(name, sch)][2] - store[(name, sch)][0] for name in names)
    if largest < TESTABLE_DB:
        print(f"  {sch}: NOT A TEST OF THE ESTIMATE -- the largest predicted change is {largest:.4f} dB (< {TESTABLE_DB} dB): "
              "zero is compared with zero")
print("\nACLR1: the spurs sit at offsets far inside the 400 MHz channel, so what reaches the adjacent channel is the")
print("       band-edge sliver shifted by the spur offset, at the spur level -- see the ACLR1 off/on columns.")

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for i, name in enumerate(names):
    lo = ClockProfileLO.from_config(LO_CFG, 28e9, f"bundled:{name}")
    tab = lo.spurs_at_carrier()
    ax[0].plot([f / 1e3 for f, _ in tab], [20 * np.log10(a / 2) for _, a in tab], "o", color=COLORS[i % len(COLORS)],
               label=name.replace("bench_", ""), ms=6)
ax[0].set_xscale("log")
ax[0].set(xlabel="offset from the 28 GHz carrier [kHz]", ylabel="spur level at 28 GHz [dBc]", title="spur tables of the bundled profiles, scaled")
ax[0].axvline(120.0, color="#8a8a85", lw=0.8, ls=":")
ax[0].annotate("subcarrier spacing", (120.0, ax[0].get_ylim()[0] + 2), fontsize=7, color="#555", rotation=90)
ax[0].legend(fontsize=6)
x = np.arange(len(names))
for j, sch in enumerate(SCHEMES):
    off = [store[(n, sch)][0] for n in names]
    on = [store[(n, sch)][1] for n in names]
    pred = [store[(n, sch)][2] for n in names]
    ax[1].plot(x + 0.15 * j, off, "s", mfc="none", color=COLORS[j], label=f"{sch}: spurs off")
    ax[1].plot(x + 0.15 * j, on, "o", color=COLORS[j], label=f"{sch}: spurs on")
    ax[1].plot(x + 0.15 * j, pred, "_", ms=12, mew=1.5, color="#8a8a85", label="small-angle estimate" if j == 0 else None)
ax[1].set_xticks(x, [n.replace("bench_", "")[:14] for n in names], rotation=45, ha="right", fontsize=7)
ax[1].set(ylabel="OTA EVM at the beam [dB]  (lower is better)", title="EVM with the spur table off / on" + (" (smoke)" if smoke() else ""))
ax[1].legend(fontsize=7)
fig.savefig(os.path.join(OUT, "ex07_lo_spurs.png"), bbox_inches="tight")

# ------------------------------------------------------------------ Part 3: the synthetic probe, level x offset
print(f"\nPart 3 — synthetic spur on the curve of {PROBE_BASE} (a stimulus, not that PLL's spurs):")
print(f"         one spur, level at 28 GHz x offset; change spurs-on minus spurs-off at the {THETA0:.0f} deg beam.")
print(f"         An estimate holds within {EVM_TOL_DB} dB (EVM) / {ACLR_TOL_DB} dB (ACLR1); 'test' = loud enough to score.")
s_off = probe_sim([(10e6, -40.0)], False, tag="off")
off = {sch: s_off.run(THETA0, sch) for sch in SCHEMES}
base_off = sim_for(PROBE_BASE, False).run(THETA0, "none")
assert base_off.beam.evm_db == off["none"].beam.evm_db and base_off.beam.aclr1_db == off["none"].beam.aclr1_db, \
    "the probe with its spurs off is not the bundled profile with its spurs off"
print("         spurs off (bit-identical to the bundled profile's): " + ", ".join(
    f"{sch} EVM {off[sch].beam.evm_db:.2f} ACLR1 {off[sch].beam.aclr1_db:.2f}" for sch in SCHEMES))
probe_rows, raw = [], {}
for f in PROBE_OFFSETS_HZ:
    for lvl in PROBE_LEVELS_DBC:
        s_on = probe_sim([(f, lvl)], True)
        est = spur_estimates(s_on)
        for sch in SCHEMES:
            r, o = s_on.run(THETA0, sch).beam, off[sch].beam
            d_evm, d_aclr = r.evm_db - o.evm_db, r.aclr1_db - o.aclr1_db
            p_long = power_add_db(o.evm_db, est["long_run"]) - o.evm_db
            p_burst = power_add_db(o.evm_db, est["in_burst"]) - o.evm_db
            p_adj = power_add_db(o.aclr1_db, est["adjacent"]) - o.aclr1_db
            naive_adj = power_add_db(o.aclr1_db, lvl) - o.aclr1_db
            raw[(f, lvl, sch)] = (o.evm_db, r.evm_db, est["in_burst"], s_on.elements[0].spurs[0][1])
            probe_rows.append({"offset": fmt_hz(f), "f_hz": f, "dBc@28G": lvl, "scheme": sch,
                               "dEVM": d_evm, "long_run": p_long, "in_burst": p_burst,
                               "err long": d_evm - p_long, "err burst": d_evm - p_burst, "EVM test": p_long >= TESTABLE_DB,
                               "dACLR1": d_aclr, "adjacent": p_adj, "err adj": d_aclr - p_adj, "ACLR test": naive_adj >= TESTABLE_DB})
        print(f"  {fmt_hz(f):>9s} {lvl:6.1f} dBc: " + "; ".join(
            f"{x['scheme']} dEVM {x['dEVM']:+.2f} (long {x['long_run']:+.2f}, burst {x['in_burst']:+.2f}) "
            f"dACLR1 {x['dACLR1']:+.2f} (adj {x['adjacent']:+.2f})" for x in probe_rows[-len(SCHEMES):]), flush=True)
print(table([{k: v for k, v in x.items() if k != "f_hz"} for x in probe_rows]))
print("\n  scored against the tolerances (testable points only):")
for sch in SCHEMES:
    for name, key, flag, tol in (("long_run", "err long", "EVM test", EVM_TOL_DB), ("in_burst", "err burst", "EVM test", EVM_TOL_DB),
                                 ("adjacent", "err adj", "ACLR test", ACLR_TOL_DB)):
        pts = [x for x in probe_rows if x["scheme"] == sch and x[flag]]
        if not pts:
            print(f"  {sch:5s} {name:9s}: NOT A TEST -- no testable point")
            continue
        bad = [x for x in pts if abs(x[key]) > tol]
        worst = max(pts, key=lambda x: abs(x[key]))
        print(f"  {sch:5s} {name:9s}: holds at {len(pts) - len(bad)} of {len(pts)} (tolerance {tol} dB); worst {worst[key]:+.2f} dB at "
              f"{worst['offset']} {worst['dBc@28G']:.0f} dBc" + ("" if not bad else "; FAILS at " + ", ".join(
                  sorted({x["offset"] for x in bad}, key=lambda s: [fmt_hz(f) for f in PROBE_OFFSETS_HZ].index(s)))))

# ------------------------------------------------------------------ Part 4: the slow spur and its start phase
print(f"\nPart 4 — {fmt_hz(SLOW_HZ)} at {SLOW_DBC:.0f} dBc over seeds (no DPD): "
      f"{SLOW_HZ * s_off.wf.x.size / s_off.wf.fs:.2f} cycles in the burst, so the cost follows the start phase")
slow_rows = []
for seed in PROBE_SEEDS:
    a = probe_sim([(SLOW_HZ, SLOW_DBC)], False, seed, tag="slow").run(THETA0, "none").beam
    s_on = probe_sim([(SLOW_HZ, SLOW_DBC)], True, seed, tag="slow")
    est, b = spur_estimates(s_on), s_on.run(THETA0, "none").beam
    slow_rows.append({"seed": seed, "start phase deg": np.degrees(s_on.elements[0].spurs[0][2]) % 360.0, "EVM off": a.evm_db, "EVM on": b.evm_db,
                      "dEVM": b.evm_db - a.evm_db, "long_run": power_add_db(a.evm_db, est["long_run"]) - a.evm_db,
                      "in_burst": power_add_db(a.evm_db, est["in_burst"]) - a.evm_db})
    slow_rows[-1]["err long"] = slow_rows[-1]["dEVM"] - slow_rows[-1]["long_run"]
    slow_rows[-1]["err burst"] = slow_rows[-1]["dEVM"] - slow_rows[-1]["in_burst"]
print(table(slow_rows))
print(f"  measured dEVM {min(x['dEVM'] for x in slow_rows):+.2f} ... {max(x['dEVM'] for x in slow_rows):+.2f} dB over {len(slow_rows)} seeds; "
      f"worst error long_run {max(abs(x['err long']) for x in slow_rows):.2f} dB, in_burst {max(abs(x['err burst']) for x in slow_rows):.2f} dB")

# Added AFTER the first full run (not pre-registered): in_burst missed the slow spur by more than the tolerance at
# one level, and the miss shrank more slowly than the spur did.  What is left over after in_burst, as a power
# (re the signal), against the spur's peak phase a: a modelling error in the spur term would go as a^2, a cross
# term between the spur and something already in the burst (its own slow LO phase noise) as a.
print(f"\n  what in_burst leaves over at {fmt_hz(SLOW_HZ)} and at {fmt_hz(TENTH_HZ)}, seed {study_config(CFG).seed} "
      "(powers in ppm of the signal's; constant / a = a cross term, constant / a^2 = an error in the spur term):")
left_rows = []
for f in (SLOW_HZ, TENTH_HZ):
    for sch in SCHEMES:
        for lvl in PROBE_LEVELS_DBC:
            e_off, e_on, burst_db, a = raw[(f, lvl, sch)]
            left = 10 ** (e_on / 10) - 10 ** (e_off / 10) - 10 ** (burst_db / 10)
            left_rows.append({"offset": fmt_hz(f), "scheme": sch, "dBc@28G": lvl, "peak mrad": 1e3 * a,
                              "spur term ppm": 1e6 * 10 ** (burst_db / 10), "left over ppm": 1e6 * left,
                              "left / a [ppm/mrad]": 1e3 * left / a, "left / a^2 [1]": left / a ** 2})
print(table(left_rows))

# ------------------------------------------------------------------ Part 5: the level worth 0.1 dB
print(f"\nPart 5 — the spur level worth 0.1 dB of EVM (from in_burst, at {fmt_hz(TENTH_HZ)}), then run at that level:")
ofdm = s_off.wf.require_ofdm_ref().config
share_db = 10 * np.log10(1.0 - TENTH_HZ / (ofdm.n_active_tones * ofdm.scs_hz))
tenth_rows = []
for sch in SCHEMES:
    o = off[sch].beam
    lvl = o.evm_db + 10 * np.log10(10 ** 0.01 - 1.0) - 10 * np.log10(2.0) - share_db
    r = probe_sim([(TENTH_HZ, lvl)], True, tag="tenth").run(THETA0, sch).beam
    tenth_rows.append({"scheme": sch, "EVM off": o.evm_db, "level dBc@28G": lvl, "EVM_off - level": o.evm_db - lvl,
                       "predicted dEVM": 0.1, "measured dEVM": r.evm_db - o.evm_db})
print(table(tenth_rows))

fig2, ax2 = plt.subplots(1, len(SCHEMES) + 1, figsize=(4.3 * (len(SCHEMES) + 1), 3.9))
for j, sch in enumerate(SCHEMES):
    for i, f in enumerate(PROBE_OFFSETS_HZ):
        pts = [x for x in probe_rows if x["scheme"] == sch and x["f_hz"] == f]
        ax2[j].plot([x["dBc@28G"] for x in pts], [x["dEVM"] for x in pts], "o", color=COLORS[i], label=f"{fmt_hz(f)}: measured")
        ax2[j].plot([x["dBc@28G"] for x in pts], [x["in_burst"] for x in pts], "-", color=COLORS[i], lw=1.0)
    pts = [x for x in probe_rows if x["scheme"] == sch and x["f_hz"] == PROBE_OFFSETS_HZ[0]]
    ax2[j].plot([x["dBc@28G"] for x in pts], [x["long_run"] for x in pts], "--", color="#8a8a85", lw=1.0, label="long_run estimate")
    ax2[j].set(xlabel="spur level at 28 GHz [dBc]", ylabel="EVM change, spurs on - off [dB]",
               title=f"{sch}: markers measured, lines in_burst" + (" (smoke)" if smoke() else ""))
    ax2[j].legend(fontsize=6)
for i, f in enumerate(PROBE_OFFSETS_HZ):
    for sch, ls, mk in zip(SCHEMES, ("-", "--"), ("o", "s")):
        pts = [x for x in probe_rows if x["scheme"] == sch and x["f_hz"] == f]
        ax2[-1].plot([x["dBc@28G"] for x in pts], [x["dACLR1"] for x in pts], mk, color=COLORS[i], mfc="none" if sch != "none" else None,
                     label=f"{fmt_hz(f)}, {sch}")
        ax2[-1].plot([x["dBc@28G"] for x in pts], [x["adjacent"] for x in pts], ls, color=COLORS[i], lw=1.0)
ax2[-1].set(xlabel="spur level at 28 GHz [dBc]", ylabel="ACLR1 change, spurs on - off [dB]", title="ACLR1: markers measured, lines adjacent")
ax2[-1].legend(fontsize=6)
fig2.savefig(os.path.join(OUT, "ex07_spur_probe.png"), bbox_inches="tight")
done(t0, fig2, "ex07_spur_probe.png")
