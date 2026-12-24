"""The shared LO from real pll_simulator clock profiles (bundled)."""
import numpy as np
import pytest

from arraytx import ArraySim, config_from_dict, default_config, load_config
from arraytx.lo import ClockProfileLO, list_bundled, resolve_profile

LO_CFG = default_config().element.lo
#: two bundled files keep the names pll_simulator has since made aliases (its ALIASES table at
#: 59c3adf: the presets are tuned to 10.05 GHz and now say so); their ``source:`` line carries the new name
PRESET_OF = {"adpll_100m_10g": "adpll_100m_10p05g", "adpll_bb_100m_10g": "adpll_bb_100m_10p05g"}


def at28(spec):
    """The profile as the config's LO block reads it at 28 GHz."""
    return ClockProfileLO.from_config(LO_CFG, 28e9, spec)


def test_all_bundled_profiles_are_pllsim_exports_at_the_pin():
    names = list_bundled()
    assert len(names) == 18
    for n in names:
        lo = at28(f"bundled:{n}")
        assert "commit 59c3adfd917b" in lo.source and f"preset {PRESET_OF.get(n, n)}," in lo.source
        assert lo.f_grid[0] == 100.0 and abs(lo.f_grid[-1] - lo.f0_hz / 2) < 1.0
        f = np.geomspace(1e2, lo.f0_hz / 2 * 0.99, 50)     # inside the profile
        s = lo.psd(f)
        assert np.all(np.isfinite(s)) and np.all(s > 0)
        # every bundled profile needs a multiplier at 28 GHz; past the PLL's curve only its floor is left
        assert lo.multiply_by >= 2 and lo.psd(np.array([lo.f0_hz]))[0] == 2 * 10 ** (LO_CFG.multiplier_floor_dbchz / 10)
        as_is = ClockProfileLO(f"bundled:{n}")
        assert as_is.multiply_by == 1 and as_is.psd(np.array([as_is.f0_hz]))[0] == 0.0


def test_scaling_to_the_carrier_is_20log_per_ratio():
    raw = ClockProfileLO("bundled:spll_100m_8g", fout_hz=8e9)
    hi = at28("bundled:spll_100m_8g")
    f = np.geomspace(1e3, 1e8, 20)
    floor = 2 * 10 ** (LO_CFG.multiplier_floor_dbchz / 10)
    assert np.allclose((hi.psd(f) - floor) / raw.psd(f), (28 / 8) ** 2)
    assert raw.scale == 1.0 and abs(10 * np.log10(hi.scale) - 10.88) < 0.01
    keep = ClockProfileLO("bundled:spll_100m_8g", fout_hz=28e9, scale_to_fout=False)
    assert np.array_equal(keep.psd(f), raw.psd(f))


def test_rms_phase_helper():
    lo = at28("bundled:adpll_100m_10g")
    full = lo.rms_phase_rad(1e2, 1e9)
    flat = lo.rms_phase_rad(1e2, 1e9, flatten_below_hz=400e3)
    narrow = lo.rms_phase_rad(1e6, 1e9)
    assert full > narrow > 0 and flat > 0
    # beyond the PLL's curve (f_in/2 = 4.667 GHz): the multiplier floor alone, -160 dBc/Hz over 1 GHz
    assert abs(lo.rms_phase_rad(6e9, 7e9) - np.sqrt(2e-16 * 1e9)) < 1e-9
    assert ClockProfileLO("bundled:adpll_100m_10g").rms_phase_rad(6e9, 7e9) == 0.0   # as is: nothing there
    assert 0 < lo.integrated_jitter_s(1e3, 1e8) < 1e-11


def test_resolve_and_config_paths(tmp_path):
    with pytest.raises(FileNotFoundError, match="bundled"):
        ClockProfileLO("bundled:nope")
    assert resolve_profile("x.yaml", base_dir="/a/b") == "/a/b/x.yaml"
    assert resolve_profile("/abs/x.yaml", base_dir="/a/b") == "/abs/x.yaml"
    cfgfile = tmp_path / "c.yaml"
    cfgfile.write_text("arraytx_config: 1\nelement:\n  lo:\n    clock_profile: sub/prof.yaml\n")
    cfg = load_config(cfgfile)
    assert cfg.element.lo.clock_profile == str((tmp_path / "sub/prof.yaml").resolve())
    cfgfile.write_text("arraytx_config: 1\nelement:\n  lo:\n    clock_profile: 'bundled:ilcm_250m_12g'\n")
    assert load_config(cfgfile).element.lo.clock_profile == "bundled:ilcm_250m_12g"


def test_evm_follows_the_in_band_lo_phase_error():
    """With an ideal PA the FR2 EVM is LO-limited (cairn/LOG.md): three
    profiles with widely different IN-BAND rms phase (100 Hz .. BW/2, flat
    below the loop BW) order the OTA EVM the same way.  Integrating to fs/2
    would not: the ILCM's noise is far out, where it costs ACLR, not EVM."""
    out = []
    for name in ("ilcm_250m_12g", "adpll_100m_10g", "bench_dartizio23_adpllbb_500m_9p2515g"):
        cfg = config_from_dict({"element": {"errors": {"enabled": False}, "pa": {"amam": "ideal", "ampm_deg_at_fs": 0.0},
                                            "lo": {"clock_profile": f"bundled:{name}"}}})
        sim = ArraySim(cfg)
        lo = sim.elements[0].tx.phasemod.cfg.lo_pn
        assert isinstance(lo, ClockProfileLO) and lo.fout_hz == 28e9
        r = sim.run(30.0, "none")
        out.append((lo.rms_phase_rad(1e2, sim.wf.bw / 2, flatten_below_hz=cfg.element.lo.loop_bw_hz), r.beam.evm_db, name))
    out.sort()
    assert max(out)[0] / min(out)[0] > 2.0, "fixture profiles should differ a lot"
    evms = [e for _, e, _ in out]
    assert evms == sorted(evms), out


# ------------------------------------------------------------- spurs (B6)
PROFILE = """f0_hz: 7000000000.0
f_hz: [100.0, 1000.0, 10000.0, 100000.0, 1000000.0, 10000000.0, 100000000.0, 3500000000.0]
l_dbc_hz: [-60.0, -80.0, -95.0, -105.0, -115.0, -135.0, -150.0, -155.0]
spurs: {spurs}
source: "arraytx test fixture (synthetic)"
"""


def _write_profile(tmp_path, name, spurs):
    rows = "[]" if not spurs else "\n" + "\n".join(f"  - {{f_hz: {f}, dbc: {d}}}" for f, d in spurs)
    p = tmp_path / f"{name}.yaml"
    p.write_text(PROFILE.format(spurs=rows))
    return str(p)


def test_spur_level_convention_and_carrier_scaling(tmp_path):
    """dbc is the single-sideband level of a sinusoidal PM: peak phase
    a = 2 * 10^(dbc/20) at the profile's f0, times fout/f0 at the carrier
    (the offset does not move).  Synthesise one spur and read the sideband
    back off the spectrum."""
    from arraytx.lo import spur_phase_rad
    fs, n = 1e8, 1 << 16
    f_spur = 50 * fs / n                                         # on-bin, 76.3 kHz
    path = _write_profile(tmp_path, "one", [(f_spur, -40.0)])
    lo = ClockProfileLO(path, fout_hz=7e9)
    (f, a), = lo.spurs_at_carrier()
    assert f == f_spur and abs(a - 2 * 10 ** (-40 / 20)) < 1e-15
    t = np.arange(n) / fs
    x = np.exp(1j * spur_phase_rad(t, [(f, a)], [0.3]))
    X = 20 * np.log10(np.abs(np.fft.fft(x)) / n)
    assert abs(X[50] - (-40.0)) < 0.1 and abs(X[-50] - (-40.0)) < 0.1 and X[0] > -0.01
    hi = at28(path)
    (f28, a28), = hi.spurs_at_carrier()
    assert f28 == f_spur and abs(20 * np.log10(a28 / a) - 20 * np.log10(28 / 7)) < 1e-9
    assert abs(hi.spur_rms_rad() - a28 / np.sqrt(2)) < 1e-15 and hi.spur_rms_rad(1e6, 2e6) == 0.0


def test_spur_rotation_of_the_output_equals_an_lo_phase_added_at_the_drive(tmp_path):
    """The chain applies the spur as exp(j phi(t)) on its output.  Driving
    the SAME chain (spurs off) with x * exp(j phi) instead -- the phase
    entering through the DTC -- gives the same signal to the DTC's
    re-quantisation of a different phase sequence (10-bit DTC: ~ -50 dB)."""
    path = _write_profile(tmp_path, "two", [(23040.0, -52.0), (4805760.0, -58.5)])
    off = {"element": {"errors": {"enabled": False}, "lo": {"clock_profile": path}}}
    on = ArraySim(config_from_dict(off))
    el_on = on.elements[0]
    assert len(el_on.spurs) == 2 and el_on.run(on.x, on.wf).info["element"]["lo_spurs"] == 2
    cfg_off = config_from_dict({"element": {"errors": {"enabled": False},
                                            "lo": {"clock_profile": path, "spurs": False}}})
    el_off = ArraySim(cfg_off).elements[0]
    assert el_off.spurs == []
    from arraytx.lo import spur_phase_rad
    from arraytx.vendor.polartx.waveforms.base import Waveform
    from dataclasses import replace
    t = np.arange(on.x.size) / on.fs
    phi = spur_phase_rad(t, [(f, a) for f, a, _ in el_on.spurs], [p for _, _, p in el_on.spurs])
    y_on = el_on.run(on.x, on.wf).y
    y_rot = el_off.run(on.x * np.exp(1j * phi), replace(on.wf, x=on.x * np.exp(1j * phi))).y
    rel = 20 * np.log10(np.linalg.norm(y_on - y_rot) / np.linalg.norm(y_on))
    assert rel < -40.0, rel
    assert isinstance(on.wf, Waveform)
    # and the two are far from each other without the rotation: the spurs are not a no-op
    y_plain = el_off.run(on.x, on.wf).y
    assert 20 * np.log10(np.linalg.norm(y_on - y_plain) / np.linalg.norm(y_on)) > -45.0


def test_a_spur_costs_evm_by_its_in_band_share_and_aclr_by_the_copy_it_shifts_out(tmp_path):
    """exp(j a sin(2 pi f t)) puts two copies of the signal at +- f, each at
    20 log10(a / 2).  What lands on occupied tones is EVM, what lands in the
    adjacent channel's measurement band is ACLR.  A spur at 100 MHz (B = 380
    MHz occupied) costs EVM_off (+) 20 log10(a / sqrt 2) + 10 log10(1 - f / B)
    -- 1.3 dB less than its rms phase says -- and the 70 MHz of its copy
    inside the 360 MHz ACLR band; one at the channel spacing costs no EVM at
    all and sets ACLR1 to ACLR1_off (+) its level (ex07 Part 3; tolerances
    ex22's 0.1 dB / 0.3 dB)."""
    level = -30.0                                            # dBc at 28 GHz
    at_f0 = level - 20 * np.log10(28.0 / 7.0)                # the fixture profile is at 7 GHz
    sims = {}
    for name, f in (("part", 100e6), ("out", 400e6)):
        path = _write_profile(tmp_path, name, [(f, at_f0)])
        for on in (False, True):
            sims[(name, on)] = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": path, "spurs": on}}}), n_symbols=2)
    (f_part, a), = [(f, a) for f, a, _ in sims[("part", True)].elements[0].spurs]
    assert f_part == 100e6 and abs(20 * np.log10(a / 2) - level) < 1e-9
    off = sims[("part", False)].run(30.0, "none").beam
    assert off.evm_db == sims[("out", False)].run(30.0, "none").beam.evm_db       # spurs off: the table is not in the signal
    wf = sims[("part", True)].wf
    ofdm = wf.require_ofdm_ref().config
    b_occ, meas = ofdm.n_active_tones * ofdm.scs_hz, 0.9 * wf.bw
    add = lambda x, y: 10 * np.log10(10 ** (x / 10) + 10 ** (y / 10))  # noqa: E731
    rms_db = 20 * np.log10(a / np.sqrt(2))

    r = sims[("part", True)].run(30.0, "none").beam
    assert abs(r.evm_db - add(off.evm_db, rms_db + 10 * np.log10(1 - f_part / b_occ))) < 0.1
    assert r.evm_db < add(off.evm_db, rms_db) - 0.5, "the rms phase alone overstates a spur this far out"
    inside = (f_part + b_occ / 2) - (wf.bw - meas / 2)       # of the upper copy, in the upper adjacent band
    assert abs(r.aclr1_db - add(off.aclr1_db, level + 10 * np.log10(inside / meas))) < 0.3
    assert r.aclr1_db > off.aclr1_db + 1.0

    r = sims[("out", True)].run(30.0, "none").beam
    assert abs(r.evm_db - off.evm_db) < 0.02, "a spur past the occupied band is not an EVM term"
    assert abs(r.aclr1_db - add(off.aclr1_db, level)) < 0.3
    assert r.aclr1_db > off.aclr1_db + 5.0


def test_spur_phases_are_drawn_then_zeroed_and_shared_with_the_lo(tmp_path):
    path = _write_profile(tmp_path, "three", [(62400.0, -65.6), (1e6, -90.0)])
    none = _write_profile(tmp_path, "none", [])
    base = {"array": {"n_elements": 3}, "element": {"lo": {"clock_profile": path}}}
    shared = ArraySim(config_from_dict(base))
    assert shared.elements[0].spurs == shared.elements[1].spurs == shared.elements[2].spurs
    own = ArraySim(config_from_dict({"array": {"n_elements": 3},
                                     "element": {"lo": {"clock_profile": path, "shared": False}}}))
    assert own.elements[0].spurs != own.elements[1].spurs
    assert [f for f, _, _ in own.elements[0].spurs] == [62400.0, 1e6]
    # switch off: the element equals one built from a profile without spurs, bit for bit
    off = ArraySim(config_from_dict({"array": {"n_elements": 3},
                                     "element": {"lo": {"clock_profile": path, "spurs": False}}}))
    ref = ArraySim(config_from_dict({"array": {"n_elements": 3}, "element": {"lo": {"clock_profile": none}}}))
    assert off.elements[1].spurs == [] and ref.elements[1].spurs == []
    assert np.array_equal(off.run(30.0, "none").ys, ref.run(30.0, "none").ys)
    # and the other draws never moved: errors are the same with spurs on or off
    assert shared.elements[2].errors == off.elements[2].errors


# ------------------------------------------- the integer multiplier chain (B10)
def test_the_chain_to_the_carrier_is_an_integer_multiplier():
    """A profile well below the carrier is a PLL retuned to fout / N behind an
    integer x N multiplier, N the nearest integer -- never x 2.8.  Closer than
    x 1.5 there is no multiplier, and its two numbers are then not needed;
    with one they are required (no default: nothing measures a multiplier)."""
    for n in list_bundled():
        lo = at28(f"bundled:{n}")
        ratio = 28e9 / lo.f0_hz
        assert lo.multiply_by == int(np.floor(ratio + 0.5)) >= 2
        assert abs(lo.f_in_hz * lo.multiply_by - 28e9) < 1e-3
        assert abs(lo.retune_db - 20 * np.log10(lo.f_in_hz / lo.f0_hz)) < 1e-12 and abs(lo.retune_db) < 20 * np.log10(1.25)
        assert f"x{lo.multiply_by} multiplier" in lo.describe()
    near = ClockProfileLO("bundled:ilcm_250m_12g", fout_hz=14e9)           # 1.17 x: a retune, no multiplier
    assert near.multiply_by == 1 and near.harmonic_leak() is None and "no multiplier" in near.describe()
    assert near.psd(np.array([near.f0_hz]))[0] == 0.0
    with pytest.raises(ValueError, match="floor_dbchz and spur_rejection_db"):
        ClockProfileLO("bundled:ilcm_250m_12g", fout_hz=28e9)


def test_the_multiplied_curve_and_spurs_are_pll_simulators():
    """arraytx's curve and spur levels behind the multiplier are what
    pll_simulator's own multiply_curve / multiply_spurs give for the retuned
    profile (vendored, export/clock_profile.py) -- up to where the PLL's
    curve ends; the floor alone above."""
    from arraytx.vendor.polartx.vendor.pllsim.export.clock_profile import multiply_curve, multiply_spurs
    floor, rej = LO_CFG.multiplier_floor_dbchz, LO_CFG.multiplier_harmonic_rejection_db
    for n in ("adpll_100m_10g", "sspll_frac_19p2m_4p806g", "bench_elshazly13_mdll_375m_1p5g"):   # all retune DOWN
        lo = at28(f"bundled:{n}")
        assert lo.f_in_hz < lo.f0_hz and lo.f_curve_end_hz == lo.f_in_hz / 2
        keep = lo.f_grid <= lo.f_in_hz / 2
        grid, l_out = multiply_curve(lo.f_in_hz, lo.f_grid[keep], lo.l_dbc[keep] + lo.retune_db, lo.multiply_by, floor)
        mine = 10 * np.log10(lo.psd(grid) / 2.0)
        inside = grid <= lo.f_grid[keep][-1]               # the last retained grid point; no extrapolation past it
        assert np.max(np.abs(mine[inside] - l_out[inside])) < 1e-9
        above = grid > lo.f_in_hz / 2
        assert above.any() and np.allclose(mine[above], floor, atol=1e-12) and np.allclose(l_out[above], floor)
        rows = [(s["f_hz"], s["dbc"] + lo.retune_db) for s in lo.spurs]
        theirs = multiply_spurs(rows, lo.f_in_hz, lo.multiply_by, rej)
        mine_db = sorted((f, 20 * np.log10(a / 2)) for f, a in lo.spurs_at_carrier())
        assert theirs[-1] == (lo.f_in_hz, -rej)             # the N - 1 / N + 1 pair, last (f_in is the largest offset)
        assert np.allclose(mine_db, theirs[:-1], atol=1e-9)
        f_leak, a_leak = lo.harmonic_leak()
        assert f_leak == lo.f_in_hz and abs(20 * np.log10(a_leak / 2) + rej) < 1e-12
    up = at28("bundled:bench_wu19_spll_frac_52m_6p253g")           # retuned UP, 6.253 -> 7 GHz
    assert up.f_curve_end_hz == up.f0_hz / 2                # the profile ends first: nothing invented up to f_in / 2
    assert up.psd(np.array([0.5 * (up.f0_hz / 2 + up.f_in_hz / 2)]))[0] == 2 * 10 ** (floor / 10)


def test_the_harmonic_pair_is_injected_only_where_the_grid_holds_it(tmp_path):
    """The multiplier's N - 1 / N + 1 pair sits at f_in, GHz away: on the FR2
    os-4 grid (+-983 MHz) it is never injected.  A profile whose PLL runs at
    700 MHz (x 40) puts it on the grid; it is then one more spur, gated with
    element.lo.spurs, its start phase from a stream of its own -- so the
    PLL spurs' phases are the same with or without it (invariant 5)."""
    text = PROFILE.replace("f0_hz: 7000000000.0", "f0_hz: 700000000.0").replace("3500000000.0", "350000000.0")
    low = tmp_path / "low.yaml"
    low.write_text(text.format(spurs="\n  - {f_hz: 62400.0, dbc: -65.6}"))
    high = _write_profile(tmp_path, "high", [(62400.0, -65.6)])
    on = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": str(low)}}}), n_symbols=2)
    lo = on.elements[0].tx.phasemod.cfg.lo_pn
    assert lo.multiply_by == 40 and lo.f_in_hz == 700e6 < on.fs / 2
    assert [f for f, _, _ in on.elements[0].spurs] == [62400.0, 700e6]
    assert abs(on.elements[0].spurs[1][1] - 2 * 10 ** (-40 / 20)) < 1e-15
    off_grid = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": high}}}), n_symbols=2)
    assert off_grid.elements[0].tx.phasemod.cfg.lo_pn.f_in_hz == 7e9 > off_grid.fs / 2
    assert [f for f, _, _ in off_grid.elements[0].spurs] == [62400.0]
    assert on.elements[0].spurs[0][2] == off_grid.elements[0].spurs[0][2]       # the PLL spur's phase did not move
    muted = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": str(low), "spurs": False}}}), n_symbols=2)
    assert muted.elements[0].spurs == []
    # the pair is in the spectrum: a copy of the signal at -40 dBc on each side, 700 MHz out
    # (measured: -37.4 dB in the two bands together with the pair, -45.7 without)
    f = np.fft.fftfreq(on.wf.n, 1.0 / on.fs)
    band, main = np.abs(np.abs(f) - 700e6) < 150e6, np.abs(f) < 190e6

    def copies_db(sim):
        p = np.abs(np.fft.fft(sim.run(0.0, "none").ys[0])) ** 2
        return 10 * np.log10(p[band].sum() / p[main].sum())
    assert copies_db(on) > copies_db(muted) + 5.0 and abs(copies_db(on) - (-40.0 + 3.0)) < 1.5


def test_the_multiplier_numbers_come_from_the_config_and_are_labelled_assumed():
    from arraytx.config import form_fields
    fields = {f.path: f for f in form_fields()}
    for key in ("element.lo.multiplier_floor_dbchz", "element.lo.multiplier_harmonic_rejection_db"):
        assert fields[key].source == "assumed" and "no multiplier measurement" in fields[key].ref
    quiet = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": "bundled:adpll_100m_10g"}}}), n_symbols=2)
    loud = ArraySim(config_from_dict({"element": {"lo": {"clock_profile": "bundled:adpll_100m_10g",
                                                         "multiplier_floor_dbchz": -120.0}}}), n_symbols=2)
    f = np.array([3e8])
    a, b = quiet.elements[0].tx.phasemod.cfg.lo_pn.psd(f)[0], loud.elements[0].tx.phasemod.cfg.lo_pn.psd(f)[0]
    assert abs((b - a) - 2 * (10 ** -12.0 - 10 ** -16.0)) < 1e-18
    assert loud.run(30.0, "none").beam.aclr1_db > quiet.run(30.0, "none").beam.aclr1_db + 1.0   # a -120 floor shows
