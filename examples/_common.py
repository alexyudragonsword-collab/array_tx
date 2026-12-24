"""Shared bits for the examples: output dir, smoke flag, plot style, the
engine line every example prints first."""
from __future__ import annotations

import os
import pathlib
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

#: categorical slots (fixed order, never cycled) for the three DPD schemes
SCHEME_COLORS = {"none": "#2a78d6", "per_element": "#eb6834", "array": "#1baf7a"}
SCHEME_LABELS = {"none": "no DPD", "per_element": "per-element ILA-GMP", "array": "array ILA-GMP (OTA)"}
#: and for the three coupling sources (a separate figure, so the same slots)
SOURCE_COLORS = {"analytic": "#2a78d6", "survey": "#eb6834", "touchstone": "#1baf7a"}

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 130, "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e3e2dd", "grid.linewidth": 0.6,
    "axes.edgecolor": "#8a8a85", "lines.linewidth": 1.6,
    "legend.frameon": False,
})


#: The grid the examples run on, as a multiple of the FFT rate (the former ROADMAP B2; CHANGELOG).
#: The configs leave ``sim.oversampling`` at the standard's 4 -- the grid ON the
#: DTC / DPA clock, which is what the tests, the GUI and the phone run: one run
#: is 4 x cheaper there, and an 8 x 8 run needs 2 GB instead of 6.  ex22 shows
#: what that grid costs: ACLR and the visible-band mask read 0.3 - 0.6 dB
#: conservative, ACLR2 2.1 dB, scalar EVM up to 0.5 dB optimistic; os 16 is
#: where they have converged (the full-scale mask aside).  So the numbers the
#: examples print, and the README and cairn/ quote, are taken at 16, and every
#: banner says so.  This is the ONE place that says 16; an example that needs
#: another grid sets it itself and says why (ex22 sweeps it; ex00 is the
#: polar_tx anchor; the outphasing rows of ex12 and ex13 were taken at os 4
#: while that chain's clock followed the grid, and stay there until the
#: project owner moves them -- ROADMAP E2).
STUDY_OS = 16


def study_config(path, topology: str = "polar"):
    """``load_config(path)`` on the examples' grid (``STUDY_OS``) for the polar
    element; for any other topology the grid is left at the config's, where
    those examples' numbers were taken (their clock followed the grid until
    polar_tx's nr_outphasing / nr_rfdac; moving them to os 16 is ROADMAP E2)."""
    from arraytx import load_config
    cfg = load_config(path)
    if topology == "polar":
        cfg.sim.oversampling = STUDY_OS
    return cfg


def resumable(kind: str, cfg, key, fn):
    """``fn()``, checkpointed -- for the examples that run for hours on a
    machine that may restart under them.  Off unless ``ARRAYTX_RESUME`` names
    a directory: then the value of ``fn()`` is stored there under a hash of
    (kind, the WHOLE config, key, smoke flag) and read back the next time the
    same point is asked for, so a rerun picks up where the last one stopped.

    The config is the only truth (invariant 1), so the whole config plus the
    call's own arguments name a run completely -- as long as the code is the
    same: the directory belongs to ONE version of src/ and of the example and
    must be deleted with any change to either.  Values go through pickle, so
    floats and arrays come back bit for bit."""
    d = os.environ.get("ARRAYTX_RESUME")
    if not d:
        return fn()
    import dataclasses
    import hashlib
    import pickle
    name = repr((kind, dataclasses.asdict(cfg), key, smoke()))
    path = os.path.join(d, hashlib.sha256(name.encode()).hexdigest()[:32] + ".pkl")
    if os.path.exists(path):
        with open(path, "rb") as f:
            stored_name, value = pickle.load(f)
        assert stored_name == name, f"resume cache collision in {path}"
        return value
    value = fn()
    os.makedirs(d, exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        pickle.dump((name, value), f)
    os.replace(path + ".tmp", path)
    return value


def bank_out(bank):
    """A trained DPD bank made storable for ``resumable``: without its model
    factories (lambdas, which do not pickle).  ``bank_in`` puts them back."""
    for d in bank.per_element + ([bank.array] if bank.array is not None else []):
        d.model_factory = None
    return bank


def bank_in(bank, cfg):
    from arraytx.dpd import make_ila
    factory = make_ila(cfg).model_factory
    for d in bank.per_element + ([bank.array] if bank.array is not None else []):
        d.model_factory = factory
    return bank


def smoke() -> bool:
    return os.environ.get("ARRAYTX_SMOKE", "") not in ("", "0")


def banner(title: str, sim) -> float:
    print("=" * 78)
    print(title)
    print("=" * 78)
    print(_engine(sim))
    print(f"standard {sim.standard.name}: f0 {sim.f0 / 1e9:.1f} GHz, BW {sim.wf.bw / 1e6:.0f} MHz, "
          f"fs {sim.fs / 1e9:.5f} GS/s, {sim.n_symbols} OFDM symbols ({sim.wf.n} samples)"
          + ("  [ARRAYTX_SMOKE: short burst]" if smoke() else ""))
    g = sim.geom
    shape = f"{g.n_x} x lambda/2 linear" if g.is_linear else f"{g.n_x} x {g.n_y} grid ({g.spacing_lambda:g} / {g.spacing_y_lambda:g} lambda), scan plane phi {g.plane_phi_deg:g} deg"
    print(f"array: {shape}, coupling {sim.coupling.source}, max |S_kj| {sim.coupling.max_offdiag_db():.1f} dB")
    return time.time()


def _engine(sim) -> str:
    from arraytx.report import engine_line
    return engine_line([e.engine for e in sim.elements], sim.cfg.element.topology,
                       int(sim.standard.oversampling.value), sim.hold)


def done(t0: float, fig, name: str) -> None:
    path = os.path.join(OUT, name)
    fig.savefig(path, bbox_inches="tight")
    print(f"\nplots -> {path}   ({time.time() - t0:.1f} s)")
    sys.stdout.flush()


def diagnostic_table(result) -> str:
    from arraytx.report import table
    rows = [c.row() for c in result.conducted]
    return "conducted PA-output metrics — DIAGNOSTIC ONLY (invariant 2: not acceptance numbers)\n" + table(rows)


# ---- the synthetic spur probe shared by ex07 / ex22 (ROADMAP B13)

def spur_probe(base, spurs_at_carrier, lo_cfg, carrier_hz, tag):
    """A clock-profile file whose L(f) curve is the bundled ``base`` profile's,
    value for value, and whose spur table is REPLACED by ``spurs_at_carrier``
    = [(offset_hz, dbc at the carrier), ...].  The levels are a sweep axis, a
    stimulus -- not the spurs of that PLL or of any PLL -- and the file's
    source: line says so.  Returns the path (under examples/out/_probe)."""
    import math
    import re
    from arraytx.lo import ClockProfileLO, resolve_profile
    src = f"bundled:{base}"
    lo = ClockProfileLO.from_config(lo_cfg, carrier_hz, src)
    to_f0 = -10.0 * math.log10(lo.scale)               # the profile holds levels at its own f0
    text = pathlib.Path(resolve_profile(src)).read_text(encoding="utf-8")
    keys = [(m.group(1), m.start()) for m in re.finditer(r"^([A-Za-z_0-9]+):", text, flags=re.M)]
    keep = []
    for (key, start), nxt in zip(keys, keys[1:] + [(None, len(text))]):
        if key not in ("spurs", "source"):
            keep.append(text[start:nxt[1]])
    rows = "".join(f"\n  - {{f_hz: {float(f)!r}, dbc: {float(d) + to_f0!r}}}" for f, d in spurs_at_carrier) or " []"
    out = "".join(keep) + f"spurs:{rows}\n" + (
        f'source: "arraytx synthetic spur probe: the curve of {base}, spur table replaced by a stimulus (not a PLL)"\n')
    d = os.path.join(OUT, "_probe")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{tag}.yaml")
    pathlib.Path(path).write_text(out, encoding="utf-8")
    got = ClockProfileLO.from_config(lo_cfg, carrier_hz, path)
    if not ((got.f_grid == lo.f_grid).all() and (got.l_dbc == lo.l_dbc).all() and got.f0_hz == lo.f0_hz):
        raise AssertionError(f"{path}: the probe's curve is not the base profile's")
    return path


def spur_estimates(sim, bw_hz=None):
    """What the element's spur table should cost, three ways (dB re the signal):

    ``long_run``  20 log10 of sqrt(sum a^2 / 2): the rms phase of the table
                  over many cycles -- ex07 Part 2's estimate.
    ``in_burst``  the same with (a) the rms taken over THIS burst about its
                  mean (the scalar equaliser removes one phase for the burst,
                  and a spur slower than the burst is partly that phase) and
                  (b) each spur weighted by the share 1 - f / B of its two
                  shifted signal copies that lands on occupied tones (a spur
                  at f >= B puts both copies outside the band).
    ``adjacent``  the level the copies put in the first adjacent channel:
                  per spur 20 log10(a / 2) times the share of the copy inside
                  the ACLR measurement band, relative to the main channel's
                  own share (aclr_multi: 0.9 x bw at +- bw).
    B is the occupied bandwidth (active tones x subcarrier spacing)."""
    import numpy as np
    from arraytx.lo import spur_phase_rad
    el = sim.elements[0]
    wf = sim.wf
    cfg = wf.require_ofdm_ref().config
    b_occ = cfg.n_active_tones * cfg.scs_hz
    bw = wf.bw if bw_hz is None else bw_hz
    meas = 0.9 * bw
    t = np.arange(wf.x.size) / wf.fs
    long_run = in_burst = adjacent = 0.0
    for f, a, psi in el.spurs:
        long_run += a * a / 2.0
        phi = spur_phase_rad(t, [(f, a)], [psi])
        in_burst += float(np.var(phi)) * max(0.0, 1.0 - f / b_occ)
        lo_edge, hi_edge = max(f - b_occ / 2, bw - meas / 2), min(f + b_occ / 2, bw + meas / 2)
        adjacent += (a / 2.0) ** 2 * max(0.0, hi_edge - lo_edge) / min(b_occ, meas)
    db = lambda v: 10.0 * np.log10(v) if v > 0 else -np.inf  # noqa: E731
    return {"long_run": db(long_run), "in_burst": db(in_burst), "adjacent": db(adjacent)}


# ---- DPD-table helpers shared by ex13 / ex14 / ex15 (one definition, so the 4 x 1
# and 8 x 8 table answers are scored the same way)

def aclr_at(sim, bank, theta):
    """OTA ACLR1 at the beam when ``bank`` predistorts the drives for ``theta``."""
    from arraytx.dpd import predistort_drives
    from arraytx.metrics import ota_metrics
    drives = predistort_drives(bank, sim.x, sim.geom, theta, sim.fs, sim.cfg.beam.steering)
    _, _, rs = sim.radiate(drives)
    return ota_metrics(sim.far_field(rs, theta), sim.wf, theta, "beam", offsets=(1,), with_sem=False).aclr1_db


def bracket(grid, theta):
    """The grid angles just below and just above ``theta`` (equal on a grid angle)."""
    lo = max(g for g in grid if g <= theta + 1e-9)
    hi = min(g for g in grid if g >= theta - 1e-9)
    return lo, hi


def element_loads(sim, theta):
    """|1 + Gamma_k| per element under the undistorted steered drives (one radiate)."""
    import numpy as np
    from arraytx.beam import steer

    def loads():
        sim.radiate(steer(sim.x, sim.geom, theta, sim.fs, sim.cfg.beam.steering))
        return np.array(sim.last_load_pull["abs_1pg_mean"])
    return resumable("element_loads", sim.cfg, (sim.n_symbols, float(theta)), loads)


def edge_mask(geom):
    """True for the elements on the grid's border."""
    return (geom.ix == 0) | (geom.ix == geom.n_x - 1) | (geom.iy == 0) | (geom.iy == geom.n_y - 1)


# ---- scan-design helpers shared by ex16 / ex17

#: design targets (source: assumed -- design choices, not specification limits)
ACLR_TARGET_DBC = -45.0
EVM_TARGET_DB = -25.0
#: the DPD table's worst interpolation loss, per array, as measured on the
#: examples' grid (os 16; ex14: 4 x 1 nine banks +0.31 dB; ex15: 8 x 8 ten
#: banks +0.37 dB) -- carried as an ACLR margin.  On os 4 the same two tables
#: lose 0.30 / 0.35 dB.
TABLE_MARGIN_DB = {"4 x 1": 0.31, "8 x 8": 0.37}


def design_sweep(cfg_path, angles, backoffs, cfrs, *, n_symbols=None, label="", tweak=None):
    """Per-element DPD retrained at each angle (the table entry), load pull on,
    over CFR x output backoff.  ``tweak(cfg)`` adjusts the config (a sensitivity
    case).  Rows: beam deg, CFR, backoff, ACLR1, EVM, loaded array efficiency."""
    from arraytx import ArraySim
    rows = []
    for cfr in cfrs:
        for bo in backoffs:
            cfg = study_config(cfg_path)
            cfg.element.pa.load_pull.enabled = True
            cfg.element.pa.backoff_db = bo
            cfg.sim.cfr_papr_db = cfr
            if tweak is not None:
                tweak(cfg)

            def point(cfg=cfg):
                sim, out = ArraySim(cfg, n_symbols=n_symbols), []
                for th in angles:
                    r = sim.run(th, "per_element", conducted_diagnostics=False)
                    out.append({"array": label, "beam deg": th, "CFR dB": cfr, "backoff dB": bo, "ACLR1": r.beam.aclr1_db,
                                "EVM": r.beam.evm_db, "eta %": 100 * r.info["efficiency"]["eta_array_loaded"]})
                    del r       # drop the result before the next run: with the samples of 64 elements it is 2 GB on the os 16 grid
                return out
            rows += resumable("design_sweep", cfg, (n_symbols, label, [float(a) for a in angles]), point)
            print(f"  {label} CFR {cfr:.1f} backoff {bo:.0f}: " + "  ".join(
                f"{x['beam deg']:.0f}deg {x['ACLR1']:.1f}/{x['eta %']:.1f}%" for x in rows[-len(angles):]), flush=True)
    return rows


def same_setting(a, b):
    """True when two design-table rows picked the same (CFR, backoff); two
    angles where nothing met the targets (NaN) count as the same."""
    import math
    key = lambda x: tuple("none" if math.isnan(x[k]) else x[k] for k in ("CFR dB", "backoff dB"))  # noqa: E731
    return key(a) == key(b)


def meets(x, margin, aclr_target=ACLR_TARGET_DBC, evm_target=EVM_TARGET_DB):
    """A design-sweep row against the targets (the library's test, arraytx.design.meets)."""
    from arraytx.design import meets as _meets
    return _meets(x["ACLR1"], x["EVM"], margin, aclr_target, evm_target)


def design_table(rows, angles, label, margin, aclr_target=ACLR_TARGET_DBC, evm_target=EVM_TARGET_DB):
    """Per angle the most efficient setting that meets the targets, and what the
    60 deg (largest-angle) setting would give there.  The fixed setting is checked
    against the targets at every angle: where it fails, its efficiency is not a
    fair baseline and the gain is left out (NaN) and flagged."""
    nan = float("nan")
    ok_ = lambda x: meets(x, margin, aclr_target, evm_target)  # noqa: E731
    pick = {}
    for th in angles:
        ok = [x for x in rows if x["beam deg"] == th and ok_(x)]
        pick[th] = max(ok, key=lambda x: x["eta %"]) if ok else None
    fixed = pick[max(angles)]
    out = []
    for th in angles:
        p = pick[th]
        same = None if fixed is None else next(x for x in rows if x["beam deg"] == th and x["CFR dB"] == fixed["CFR dB"]
                                               and x["backoff dB"] == fixed["backoff dB"])
        same_ok = same is not None and ok_(same)
        out.append({"array": label, "beam deg": th, "CFR dB": p["CFR dB"] if p else nan, "backoff dB": p["backoff dB"] if p else nan,
                    "ACLR1": p["ACLR1"] if p else nan, "EVM": p["EVM"] if p else nan, "eta %": p["eta %"] if p else nan,
                    "eta fixed %": same["eta %"] if same else nan, "fixed meets": bool(same_ok),
                    "adaptive gain pts": (p["eta %"] - same["eta %"]) if (p and same_ok) else nan})
    return out, pick


# ---- the |1 + Gamma| backoff rule shared by ex19 / ex20 / ex21

def least_backoff(rows, theta, margin):
    """The least backoff at ``theta`` that meets the targets (NaN if none in the sweep)."""
    ok = sorted(x["backoff dB"] for x in rows if x["beam deg"] == theta and meets(x, margin))
    return ok[0] if ok else float("nan")


from arraytx.design import backoff_rule  # noqa: E402,F401  (one definition: the library's, the page uses it too)
