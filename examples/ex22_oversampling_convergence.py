"""ex22 — the grid around the element's 4x clock: are the FR2 numbers converged?

The first ex22 (2026-11-13, cairn/dtc-openloop-grid.md) refined the grid
with the DTC / DPA update clock tied to it: os 16 was a chip clocked 4x
faster, not the same chip read on a finer grid (reading T).  polar_tx#22
answered with polar_tx 0e7b7ac: the clock is the hardware's, 4 x the FFT
rate (1966.08 MHz at FR2), and a grid finer than it holds each update.
arraytx follows (arraytx.clock): the waveform (burst_on_grid), CFR and DPD
run at the clock; steering, true-time delay, the held chain output,
coupling, the far field and the metrics run on the grid.  This is reading P:
only the grid changes, os 4 / 8 / 16 / 32 = 1 / 2 / 4 / 8 grid samples per
update, fs 1.966 / 3.932 / 7.864 / 15.73 GS/s.

Pre-registered (written into this file before the full run): a reading
converges at os 4 if it is within TOL of the same reading at os 16, and
os 16 is itself converged if os 32 is within TOL of it.  ACLR and mask
margins 0.3 dB, EVM 0.1 dB.  Against the first ex22 three readings are
added, as polar_tx's ex22 has them: per-tone EVM (the hold's droop is a
linear in-band response, which per-tone equalisation removes and scalar
does not), and the stylized mask's out-of-band margin over the band the
clock's Nyquist holds ("mask", the span os 4 sees) and over the whole grid
("mask full", where the hold's images at multiples of the clock show --
unfiltered: no output filter is modelled, so this reading is not a TX's).

  Part A  ex04's case: beam 30 deg, survey and analytic coupling, no DPD /
          per-element / array DPD, noise off: beam ACLR1 / ACLR2 / EVM
          (scalar, per-tone) / mask (visible, full), sidelobe ACLR1, worst
          lit direction (pattern >= -15 dB) ACLR1; os 4 / 8 / 16 / 32.
  Part B  ex07's case: the three loudest clock-profile spur tables, spurs
          off and on (noise on -- the spurs are gated with it), no DPD and
          array DPD: the change in EVM and ACLR1 the spurs make; os 4 / 8 / 16.
          With the profiles as exported from pll_simulator 59c3adf the
          loudest table is -84 dBc at 28 GHz and the change is zero on every
          grid, so this part no longer tests anything and says so; the
          <= 0.02 dB it measured before 2026-12-16 was with the old exports'
          -37 ... -43 dBc tables (cairn/dtc-openloop-grid.md).
  Part B2 the same question with a spur that is there: ex07's synthetic
          probe (_common.spur_probe -- the cleanest bundled curve and ONE
          spur as a stimulus, not a PLL's), -40 dBc at 28 GHz, at 23.04 kHz
          (slower than the burst), 10 MHz (in band) and 400 MHz (one channel
          spacing: the copies land in the adjacent channels); os 4 / 8 / 16.
          Written before its first run: the change the spur makes is
          expected to be the same on every grid within TOL (EVM 0.1 dB,
          ACLR1 0.3 dB, against os 16) -- the spur is a rotation of the
          chain's output, the same rotation on any grid.
          How that turned out: 5 of 6 cases; with the array DPD the 10 MHz
          spur's dB change is 0.12 dB larger at os 4.  The spur's own
          power term is the same on every grid; the spurs-off EVM it is
          added to is not (Part A).  The second table of Part B2, which
          separates the two, was added after the first run.  (On the
          d13e8d3 curve the six terms it lists agreed within 0.004 dB.  On
          the 59c3adf curve the adjacent-channel floor is 2.8 dB lower and
          a seventh term clears the 0.05 dB listing threshold -- ACLR1 at
          23 kHz with the array DPD, -64 dBc, the retrained DPD's doing and
          not a copy of the spur; it spreads 0.09 dB over the grids.)
  Part C  noise on, no DPD, survey: the random floor.  The DTC jitter is
          drawn per update (it times an edge) and the LO on the grid (the
          band above the clock's Nyquist drawn fresh, the rest carried over).
  Part D  the outphasing chain and the RF-DAC.  Until polar_tx gave them NR
          presets (nr_outphasing / nr_rfdac, its #41; arraytx's E2) they ran
          with their clock on the grid, so there was nothing to converge:
          each finer grid was a faster chip (ACLR1 2 - 3 dB better per
          doubling).  Now they sit on the polar chain's plan and 4x clock.
          Cases: outphasing, outphasing with a branch source impedance
          rho 0.1 under the array's load, RF-DAC; survey and analytic
          coupling; noise off and on; no DPD / per-element / array DPD;
          beam 30 deg; os 4 / 16 / 32; Part A's readings and tolerances.
          36 cases, 108 runs (checkpointed: _common.resumable).
          The question it was run for, and the rule, were written before
          the run (cairn/LOG.md 2026-12-24, twice): if every outphasing
          reading but the full-span mask is within TOL between os 16 and
          os 32, the outphasing chain's engine line is cleared as the polar
          chain's is; the RF-DAC keeps its disclaimer whatever the grid
          says (its model has mismatch only).
          How that turned out: 164 of the 168 outphasing readings are within
          tolerance, 4 are not -- outphasing (rho 0), noise off, per-element
          DPD, both couplings: ACLR2 -0.35 / -0.36 dB and the visible mask
          +0.40 / +0.41 dB against 0.3.  So that rule says not cleared (the
          rule the owner then set is under Part D2).  Everything
          else is as the first, smaller Part D found: os 4 reads 0.4 - 0.8 dB
          conservative in ACLR1 and 2.1 - 2.5 dB in ACLR2, scalar EVM up to
          0.90 dB optimistic, the outphasing visible mask up to 3.09 dB
          conservative; the rho 0.1 cases (the one I was unsure of) and all
          12 RF-DAC cases are inside tolerance on every reading.
  Part D2 what those four readings are.  With noise off and rho 0 the
          chain's own floor is -61 dBc of quantisation residue, and a
          per-element DPD fitted to it moves the beam's ACLR1 to -67 dBc.
          Carry the predistorter trained at os 16 unchanged to os 32 and
          os 64 (it runs at the clock, whose samples are the same on every
          grid) and the readings step by <= 0.11 dB and then <= 0.03 dB: the
          chain is converged.  Retrain it on each grid and they step by up
          to 0.40 dB and back by 0.20 dB: where the fit lands on a -61 dBc
          residue is not repeatable to 0.3 dB from one grid to the next.
          With noise on the same cases are within tolerance (the fit has
          noise to average over, and the floor is -48 dBc).  Added after
          Part D's full run; it does not change that rule's verdict.
          The rule now in force (project owner, 2026-12-24, on seeing the
          above): those four readings do not count.  The outphasing chain is
          cleared as the polar chain is if (a) every noise-on outphasing
          reading of Part D is within TOL between os 16 and os 32, and (b)
          in the noise-off per-element-DPD cases the predistorter trained at
          os 16, carried unchanged to os 32, reads within TOL of os 16 --
          for both couplings (cairn/LOG.md 2026-12-24, written before D2 was
          run on the analytic coupling).  Both lines are printed; the RF-DAC
          stays disclaimed for its model.
"""
import copy

import numpy as np

from _common import banner, done, plt, resumable, smoke, spur_probe
from arraytx import ArraySim, load_config
from arraytx.dpd import predistort_drives
from arraytx.lo import ClockProfileLO, list_bundled
from arraytx.metrics import aclr1_vs_direction, ota_metrics, power_vs_direction_db
from arraytx.report import table

THETA0 = 30.0
OS = [4, 8] if smoke() else [4, 8, 16, 32]
REF, CHECK = (8, None) if smoke() else (16, 32)
OS_B = [4, 8] if smoke() else [4, 8, 16]
N_SYMBOLS = 2 if smoke() else 8
SCHEMES = ("none", "per_element") if smoke() else ("none", "per_element", "array")
# Part D: the two other decompositions of the same plan (polar_tx nr_outphasing / nr_rfdac).
# (label, topology, branch source impedance rho; rho != 0 runs with the array's load switched on)
CASES_D = (("outphasing", "outphasing", 0.0), ("outphasing rho 0.1", "outphasing", 0.1), ("rfdac", "rfdac", 0.0))
OS_D = [4, 8] if smoke() else [4, 16, 32]
NOISE_D = (False,) if smoke() else (False, True)
SCHEMES_D = ("none",) if smoke() else SCHEMES
# Part D2: the grids the one predistorter is carried across (trained on the first)
OS_D2 = [4, 8] if smoke() else [16, 32, 64]
COUPLINGS = ("survey",) if smoke() else ("survey", "analytic")
THETAS = np.arange(-90.0, 90.0 + 0.5, 6.0 if smoke() else 3.0)
# ------------------------------------------------- written before the run
TOL = {"ACLR1": 0.3, "ACLR2": 0.3, "EVM": 0.1, "EVM tone": 0.1, "mask": 0.3, "mask full": 0.3,
       "SL ACLR1": 0.3, "worst lit ACLR1": 0.3}
FFT_RATE = 4096 * 120e3
# Part B2's stimulus (a sweep axis, not a PLL's spurs)
PROBE_BASE, PROBE_DBC = "bench_dartizio23_adpllbb_500m_9p2515g", -40.0
PROBE_OFFSETS_HZ = (10e6,) if smoke() else (23.04e3, 10e6, 400e6)


def sim_for(cfg_path, os_, *, noise, profile=None, spurs=False, topology="polar", rho=0.0):
    cfg = load_config(cfg_path)
    cfg.element.topology = topology
    if rho:                               # outphasing: a finite branch source impedance, and the array's load on it
        cfg.element.outphasing.source_impedance_rel = rho
        cfg.element.pa.load_pull.enabled = True
    cfg.sim.oversampling = os_
    cfg.sim.noise = noise
    if profile is not None:
        cfg.element.lo.clock_profile = profile if profile.endswith(".yaml") else f"bundled:{profile}"
        cfg.element.lo.spurs = spurs
    return ArraySim(cfg, n_symbols=N_SYMBOLS)


def worst_lit(sim, rs):
    """Worst ACLR1 over the lit directions, the far field synthesised a few
    directions at a time (61 directions of a 15.7 GS/s burst would be 1 GB).
    Lit: the power within the clock's Nyquist -- the hold's images radiate
    elsewhere and would light directions the signal does not (first full run:
    worst lit ACLR1 os 32 - os 16 up to +1.32 dB from that alone)."""
    a, p = [], []
    for chunk in np.array_split(THETAS, max(1, len(THETAS) // 8)):
        e = sim.far_field_many(rs, chunk)
        a.append(aclr1_vs_direction(e, sim.wf, chunk))
        p.append(power_vs_direction_db(e, sim.wf))
    a, p = np.concatenate(a), np.concatenate(p)
    return float(np.max(a[(p - p.max()) >= -15.0]))


def beam_numbers(sim, scheme):
    r = sim.run(THETA0, scheme, conducted_diagnostics=False)
    tone = ota_metrics(r.far["beam"][1], sim.wf, THETA0, "beam", equalize="per_tone", with_sem=False)
    # the out-of-band margin (polar_tx ex22's): the worst margin includes the in-band
    # reference, which pins it at 0 once the out-of-band part passes
    oob = r.beam.sem["oob_margin_db"]
    return {"ACLR1": r.beam.aclr1_db, "ACLR2": r.beam.aclr2_db, "EVM": r.beam.evm_db, "EVM tone": tone.evm_db,
            # at os 4 the grid IS the visible band: its whole-grid mask is the visible one
            "mask": oob, "mask full": r.beam.extra.get("sem_full", {}).get("oob_margin_db", oob),
            "SL ACLR1": r.sidelobe.aclr1_db, "worst lit ACLR1": worst_lit(sim, r.rs)}


s0 = sim_for("configs/fr2_4el_survey.yaml", 4, noise=False)
t0 = banner("ex22  the grid around the 4x element clock: are the FR2 numbers converged? (reading P, polar_tx#22)", s0)
print(f"  oversampling {OS} -> fs {', '.join(f'{FFT_RATE * k / 1e9:.3f}' for k in OS)} GS/s, "
      f"{', '.join(str(k // 4) for k in OS)} grid samples per update of the {FFT_RATE * 4 / 1e6:.2f} MHz clock; "
      f"{N_SYMBOLS} symbols")
print("  tolerance (pre-registered): " + ", ".join(f"{m} {t}" for m, t in TOL.items()) + " dB; "
      f"os 4 against os {REF}" + (f", os {REF} against os {CHECK}" if CHECK else ""))

# ------------------------------------------------------------------ Part A
print(f"\nPart A — ex04's case, beam {THETA0:.0f} deg, noise off: reading per grid")
rowsA = []
for cpl in COUPLINGS:
    path = f"configs/fr2_4el_{cpl}.yaml"
    for sch in SCHEMES:
        got = {}
        for k in OS:
            got[k] = beam_numbers(sim_for(path, k, noise=False), sch)
            print(f"  {cpl:8s} {sch:12s} os {k:2d}: " + "  ".join(f"{m} {v:.2f}" for m, v in got[k].items()), flush=True)
        for m in TOL:
            row = {"coupling": cpl, "scheme": sch, "metric": m}
            row.update({f"os {k}": got[k][m] for k in OS})
            row[f"os4-os{REF}"] = got[4][m] - got[REF][m]
            row["os 4 ok"] = abs(row[f"os4-os{REF}"]) <= TOL[m]
            if CHECK:
                row[f"os{CHECK}-os{REF}"] = got[CHECK][m] - got[REF][m]
                row[f"os {REF} ok"] = abs(row[f"os{CHECK}-os{REF}"]) <= TOL[m]
            rowsA.append(row)
print(table(rowsA))
print("\n  per metric over every case (difference to os %d):" % REF)
for m in TOL:
    rs_ = [r for r in rowsA if r["metric"] == m]
    d4 = [r[f"os4-os{REF}"] for r in rs_]
    line = f"    {m:16s}: os 4 {min(d4):+.2f} .. {max(d4):+.2f} dB, converged at {sum(r['os 4 ok'] for r in rs_)}/{len(rs_)}"
    if CHECK:
        dc = [r[f"os{CHECK}-os{REF}"] for r in rs_]
        line += f"; os {CHECK} {min(dc):+.2f} .. {max(dc):+.2f} dB, os {REF} converged at {sum(r[f'os {REF} ok'] for r in rs_)}/{len(rs_)}"
    print(line)

# ------------------------------------------------------------------ Part B
print(f"\nPart B — ex07's case: the loudest spur tables, change spurs-on minus spurs-off (noise on), beam {THETA0:.0f} deg")
names = [n for n in list_bundled() if ClockProfileLO(f"bundled:{n}").spurs]
names.sort(key=lambda n: -ClockProfileLO.from_config(s0.cfg.element.lo, 28e9, f"bundled:{n}").spur_rms_rad())
names = names[:1] if smoke() else names[:3]
schB = ("none",) if smoke() else ("none", "array")
refB = OS_B[-1]
rowsB = []
for name in names:
    for sch in schB:
        rec = {"profile": name, "scheme": sch}
        for k in OS_B:
            off = sim_for("configs/fr2_4el_survey.yaml", k, noise=True, profile=name, spurs=False).run(
                THETA0, sch, conducted_diagnostics=False)
            on = sim_for("configs/fr2_4el_survey.yaml", k, noise=True, profile=name, spurs=True).run(
                THETA0, sch, conducted_diagnostics=False)
            rec[f"dEVM os{k}"] = on.beam.evm_db - off.beam.evm_db
            rec[f"dACLR1 os{k}"] = on.beam.aclr1_db - off.beam.aclr1_db
        rec[f"dEVM os4-os{refB}"] = rec["dEVM os4"] - rec[f"dEVM os{refB}"]
        rec[f"dACLR1 os4-os{refB}"] = rec["dACLR1 os4"] - rec[f"dACLR1 os{refB}"]
        rowsB.append(rec)
        print(f"  {name:40s} {sch:5s}: dEVM " + ", ".join("%+.2f" % rec[f"dEVM os{k}"] for k in OS_B)
              + " dB, dACLR1 " + ", ".join("%+.2f" % rec[f"dACLR1 os{k}"] for k in OS_B) + " dB", flush=True)
print(table(rowsB))
largestB = max(abs(r[f"dEVM os{k}"]) for r in rowsB for k in OS_B)
if largestB < 0.05:
    print(f"  NOT A TEST OF THE GRID -- the largest EVM change the spurs make on any grid is {largestB:.4f} dB (< 0.05 dB): "
          "there is nothing here to converge -- see Part B2")

# ------------------------------------------------------------------ Part B2
print(f"\nPart B2 — a synthetic spur at {PROBE_DBC:.0f} dBc (28 GHz) on the curve of {PROBE_BASE}: change spurs-on minus spurs-off")
print(f"          tolerance (pre-registered, against os {refB}): EVM {TOL['EVM']} dB, ACLR1 {TOL['ACLR1']} dB")
lo_cfg = load_config("configs/fr2_4el_survey.yaml").element.lo
offB2, termsB2 = {}, {}
rowsB2 = []


def own_term(on_db, off_db):
    """What the spur itself adds, as a power re the signal in dB: on (-) off.
    NaN where the change is too small to subtract (< 0.005 dB)."""
    return 10 * np.log10(10 ** (on_db / 10) - 10 ** (off_db / 10)) if on_db - off_db >= 0.005 else float("nan")


for f in PROBE_OFFSETS_HZ:
    path = spur_probe(PROBE_BASE, [(f, PROBE_DBC)], lo_cfg, 28e9, "ex22")
    label = f"{f / 1e6:g} MHz" if f >= 1e6 else f"{f / 1e3:g} kHz"
    for sch in schB:
        rec = {"offset": label, "scheme": sch}
        for k in OS_B:
            if (k, sch) not in offB2:           # the spurs-off run does not depend on the table
                offB2[(k, sch)] = sim_for("configs/fr2_4el_survey.yaml", k, noise=True, profile=path, spurs=False).run(
                    THETA0, sch, conducted_diagnostics=False).beam
            on = sim_for("configs/fr2_4el_survey.yaml", k, noise=True, profile=path, spurs=True).run(
                THETA0, sch, conducted_diagnostics=False).beam
            rec[f"dEVM os{k}"] = on.evm_db - offB2[(k, sch)].evm_db
            rec[f"dACLR1 os{k}"] = on.aclr1_db - offB2[(k, sch)].aclr1_db
            termsB2[(label, sch, k)] = (offB2[(k, sch)].evm_db, own_term(on.evm_db, offB2[(k, sch)].evm_db),
                                        offB2[(k, sch)].aclr1_db, own_term(on.aclr1_db, offB2[(k, sch)].aclr1_db))
        rec[f"dEVM os4-os{refB}"] = rec["dEVM os4"] - rec[f"dEVM os{refB}"]
        rec[f"dACLR1 os4-os{refB}"] = rec["dACLR1 os4"] - rec[f"dACLR1 os{refB}"]
        rec["converged"] = abs(rec[f"dEVM os4-os{refB}"]) <= TOL["EVM"] and abs(rec[f"dACLR1 os4-os{refB}"]) <= TOL["ACLR1"]
        rowsB2.append(rec)
        print(f"  {label:>9s} {sch:5s}: dEVM " + ", ".join("%+.2f" % rec[f"dEVM os{k}"] for k in OS_B)
              + " dB, dACLR1 " + ", ".join("%+.2f" % rec[f"dACLR1 os{k}"] for k in OS_B) + " dB", flush=True)
print(table(rowsB2))
largestB2 = max(max(abs(r[f"dEVM os{k}"]), abs(r[f"dACLR1 os{k}"])) for r in rowsB2 for k in OS_B)
if largestB2 < 0.05:
    print(f"  NOT A TEST OF THE GRID -- the largest change is {largestB2:.4f} dB")
else:
    bad = [r for r in rowsB2 if not r["converged"]]
    print(f"  the spur's cost is the same on os 4 and os {refB} within the tolerance in {len(rowsB2) - len(bad)} of {len(rowsB2)} cases; "
          f"largest os 4 - os {refB}: EVM {max(abs(r[f'dEVM os4-os{refB}']) for r in rowsB2):.2f} dB, "
          f"ACLR1 {max(abs(r[f'dACLR1 os4-os{refB}']) for r in rowsB2):.2f} dB"
          + ("" if not bad else "; NOT converged: " + ", ".join(f"{r['offset']} {r['scheme']}" for r in bad)))
    # Added AFTER the first full run (not pre-registered): one case missed the EVM tolerance, against the expectation
    # above.  A change in dB is the spur's own term over the spurs-off reading, and the spurs-off reading is itself not
    # converged at os 4 (Part A: scalar EVM optimistic, ACLR pessimistic).  The spur's own term, on (-) off as powers:
    print("\n  the spur's own term (power re the signal, dB) and the spurs-off reading it is added to, per grid:")
    own_rows = []
    for r in rowsB2:
        row = {"offset": r["offset"], "scheme": r["scheme"]}
        for k in OS_B:
            e_off, e_term, a_off, a_term = termsB2[(r["offset"], r["scheme"], k)]
            row[f"EVM off os{k}"], row[f"EVM term os{k}"] = e_off, e_term
        for k in OS_B:
            e_off, e_term, a_off, a_term = termsB2[(r["offset"], r["scheme"], k)]
            row[f"ACLR1 off os{k}"], row[f"ACLR1 term os{k}"] = a_off, a_term
        own_rows.append(row)
    print(table(own_rows))
    # scored like everything else here: only where the change is a test (>= 0.05 dB on both grids); a term read
    # off a 0.01 dB change sits 20 dB under the spur and is the difference of two rounding-sized numbers
    spread = [abs(termsB2[(r["offset"], r["scheme"], OS_B[0])][i] - termsB2[(r["offset"], r["scheme"], refB)][i])
              for r in rowsB2 for i, m in ((1, "dEVM"), (3, "dACLR1"))
              if min(r[f"{m} os{OS_B[0]}"], r[f"{m} os{refB}"]) >= 0.05]       # a rise: a fall has no term to take
    assert not any(np.isnan(s) for s in spread)
    if spread:
        print(f"  the spur's own term, os 4 - os {refB}: at most {max(spread):.3f} dB over the {len(spread)} terms whose change is "
              ">= 0.05 dB (the dB change moves with the spurs-off floor, the spur's term does not)")
    else:
        print("  NOT A TEST -- no term comes from a change of 0.05 dB or more")

# ------------------------------------------------------------------ Part C
print(f"\nPart C — noise on, no DPD, survey, beam {THETA0:.0f} deg: the random floor against the grid")
rowsC = []
for k in OS:
    r = sim_for("configs/fr2_4el_survey.yaml", k, noise=True).run(THETA0, "none", conducted_diagnostics=False)
    q = sim_for("configs/fr2_4el_survey.yaml", k, noise=False).run(THETA0, "none", conducted_diagnostics=False)
    rowsC.append({"os": k, "fs GS/s": FFT_RATE * k / 1e9, "EVM noise on": r.beam.evm_db, "EVM noise off": q.beam.evm_db,
                  "ACLR1 noise on": r.beam.aclr1_db, "ACLR1 noise off": q.beam.aclr1_db,
                  "ACLR2 noise on": r.beam.aclr2_db, "ACLR2 noise off": q.beam.aclr2_db})
print(table(rowsC))

# ------------------------------------------------------------------ Part D
print(f"\nPart D — outphasing and the RF-DAC on the same 4x clock (polar_tx nr_outphasing / nr_rfdac), "
      f"beam {THETA0:.0f} deg: reading per grid")
rowsD = []
for label, topo, rho in CASES_D:
    for cpl in COUPLINGS:
        for noise in NOISE_D:
            for sch in SCHEMES_D:
                got = {}
                for k in OS_D:
                    sim = sim_for(f"configs/fr2_4el_{cpl}.yaml", k, noise=noise, topology=topo, rho=rho)
                    assert sim.hold == k // 4, (topo, k, sim.hold)          # the clock is held, not following the grid
                    assert sim.load_pull_active == bool(rho), (label, sim.load_pull_active)
                    got[k] = resumable("ex22_part_d", sim.cfg, (N_SYMBOLS, sch), lambda sim=sim, sch=sch: beam_numbers(sim, sch))
                    print(f"  {label:18s} {cpl:8s} noise {'on ' if noise else 'off'} {sch:11s} os {k:2d}: "
                          + "  ".join(f"{m} {v:.2f}" for m, v in got[k].items()), flush=True)
                for m in TOL:
                    row = {"case": label, "coupling": cpl, "noise": "on" if noise else "off", "scheme": sch, "metric": m}
                    row.update({f"os {k}": got[k][m] for k in OS_D})
                    row[f"os4-os{REF}"] = got[4][m] - got[REF][m]
                    row["os 4 ok"] = abs(row[f"os4-os{REF}"]) <= TOL[m]
                    if CHECK:
                        row[f"os{CHECK}-os{REF}"] = got[CHECK][m] - got[REF][m]
                        row[f"os {REF} ok"] = abs(row[f"os{CHECK}-os{REF}"]) <= TOL[m]
                    rowsD.append(row)
print(table(rowsD))
print("\n  per case and metric over every coupling, noise setting and scheme (difference to os %d):" % REF)
for label, _, _ in CASES_D:
    for m in TOL:
        rs_ = [r for r in rowsD if r["metric"] == m and r["case"] == label]
        d4 = [r[f"os4-os{REF}"] for r in rs_]
        line = f"    {label:18s} {m:16s}: os 4 {min(d4):+.2f} .. {max(d4):+.2f} dB, converged at {sum(r['os 4 ok'] for r in rs_)}/{len(rs_)}"
        if CHECK:
            dc = [r[f"os{CHECK}-os{REF}"] for r in rs_]
            line += (f"; os {CHECK} {min(dc):+.2f} .. {max(dc):+.2f} dB, os {REF} converged at "
                     f"{sum(r[f'os {REF} ok'] for r in rs_)}/{len(rs_)}")
        print(line)
if CHECK:
    # what decides the outphasing chain's engine line (cairn/LOG.md 2026-12-24): every reading but the
    # full-span mask, every outphasing case; the RF-DAC is reported and stays disclaimed for its model
    judged = [r for r in rowsD if r["case"].startswith("outphasing") and r["metric"] != "mask full"]
    out = [r for r in judged if not r[f"os {REF} ok"]]
    print(f"\n  outphasing, os {CHECK} against os {REF}, the full-span mask aside: {len(judged) - len(out)} of {len(judged)} readings "
          f"within tolerance" + "".join(f"\n    OUT: {r['case']} {r['coupling']} noise {r['noise']} {r['scheme']} {r['metric']} "
                                        f"{r[f'os{CHECK}-os{REF}']:+.2f} dB" for r in out))
    # the rule in force (project owner, 2026-12-24): the noise-on readings decide, with Part D2's rule (b)
    on = [r for r in judged if r["noise"] == "on"]
    rule_a = sum(r[f"os {REF} ok"] for r in on) == len(on)
    print(f"  rule (a), noise on only: {sum(r[f'os {REF} ok'] for r in on)} of {len(on)} readings within tolerance, largest "
          f"{max(abs(r[f'os{CHECK}-os{REF}']) for r in on):.2f} dB")

# ----------------------------------------------------------------- Part D2
print(f"\nPart D2 — outphasing, noise off, per-element DPD (where Part D leaves tolerance): the predistorter trained at "
      f"os {OS_D2[0]} carried to every grid, against one retrained on each grid")
METRICS_D2 = ("ACLR1", "ACLR2", "EVM", "mask")
rowsD2 = []
for cpl in COUPLINGS:
    bank0 = None
    for k in OS_D2:
        sim = sim_for(f"configs/fr2_4el_{cpl}.yaml", k, noise=False, topology="outphasing")
        r = sim.run(THETA0, "per_element", conducted_diagnostics=False)
        if bank0 is None:
            bank0 = r.dpd
        # the predistorter runs at the clock, whose samples are the same on every grid: only its hold changes
        bank = copy.copy(bank0)
        bank.hold = sim.hold
        _, _, rs = sim.radiate(predistort_drives(bank, sim.x, sim.geom, THETA0, sim.fs, sim.cfg.beam.steering))
        fixed = ota_metrics(sim.far_field(rs, THETA0), sim.wf, THETA0, "beam")
        for how, m in (("retrained", r.beam), (f"os-{OS_D2[0]} bank", fixed)):
            rowsD2.append({"coupling": cpl, "predistorter": how, "os": k, "ACLR1": m.aclr1_db, "ACLR2": m.aclr2_db,
                           "EVM": m.evm_db, "mask": m.sem["oob_margin_db"]})
        del r, rs
for x in rowsD2:             # three decimals: the steps being compared are hundredths of a dB
    print(f"  {x['coupling']:8s} {x['predistorter']:11s} os {x['os']:2d}: " + "  ".join(f"{m} {x[m]:8.3f}" for m in METRICS_D2))
carried_out = []
for cpl in COUPLINGS:
    for how in ("retrained", f"os-{OS_D2[0]} bank"):
        v = [x for x in rowsD2 if x["coupling"] == cpl and x["predistorter"] == how]
        for n, (a, b) in enumerate(zip(v, v[1:])):
            print(f"  {cpl:8s} {how:11s} os {b['os']:2d} - os {a['os']:2d}: " + "  ".join(
                f"{m} {b[m] - a[m]:+.3f}" for m in METRICS_D2) + " dB")
            if how != "retrained" and n == 0:
                carried_out += [(cpl, m, b[m] - a[m]) for m in METRICS_D2 if abs(b[m] - a[m]) > TOL[m]]
if CHECK:
    n_b = len(COUPLINGS) * len(METRICS_D2)
    print(f"  rule (b), the os-{OS_D2[0]} predistorter carried to os {OS_D2[1]}: {n_b - len(carried_out)} of {n_b} readings within tolerance"
          + "".join(f"\n    OUT: {c} {m} {d:+.3f} dB" for c, m, d in carried_out))
    print(f"  the outphasing chain's engine line (rule of 2026-12-24, (a) and (b)): "
          f"{'cleared' if rule_a and not carried_out else 'NOT cleared'}; arraytx.report.disclaimer_for carries the verdict")

fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
for m, mk in (("ACLR1", "o-"), ("ACLR2", "s--"), ("EVM", "x:"), ("mask", "d-."), ("worst lit ACLR1", "v-.")):
    for cpl in COUPLINGS:
        for sch, col in zip(SCHEMES, ("#8a8a85", "#2a78d6", "#d6652a")):
            r = next(x for x in rowsA if x["coupling"] == cpl and x["scheme"] == sch and x["metric"] == m)
            ax[0].plot(OS, [r[f"os {k}"] - r[f"os {REF}"] for k in OS], mk, color=col, alpha=0.75,
                       label=f"{m}, {sch}" if cpl == COUPLINGS[0] else None)
ax[0].axhspan(-0.3, 0.3, color="#eef4fb", zorder=0)
ax[0].set_xscale("log", base=2)
ax[0].set_xticks(OS, [str(k) for k in OS])
ax[0].set(xlabel="oversampling (clock 4x; grid samples per update = os / 4)", ylabel=f"reading - its os-{REF} value [dB]",
          title="Part A: noise off, beam 30 deg (band = ACLR tolerance)" + (" (smoke)" if smoke() else ""))
ax[0].legend(fontsize=5, ncol=2)
for key, mk, col in (("ACLR1", "o", "#2a78d6"), ("ACLR2", "s", "#d6652a")):
    ax[1].plot([r["os"] for r in rowsC], [r[f"{key} noise on"] for r in rowsC], mk + "-", color=col, label=f"{key} noise on")
    ax[1].plot([r["os"] for r in rowsC], [r[f"{key} noise off"] for r in rowsC], mk + "--", color=col, label=f"{key} noise off")
ax[1].set_xscale("log", base=2)
ax[1].set_xticks(OS, [str(k) for k in OS])
ax[1].set(xlabel="oversampling", ylabel="beam ACLR [dBc]", title="Part C: no DPD, survey, noise on vs off")
ax[1].legend(fontsize=7)
done(t0, fig, "ex22_oversampling_convergence.png")
