"""The shared LO: one phase-noise profile for every element.

polar_tx's DTC phase modulator draws its LO phase noise from
``DTCPMConfig.lo_pn``, any object whose ``.leeson(name)`` returns something
with ``.psd(f)`` (double-sided S_phi in rad^2/Hz; polar_tx passes a pllsim
``OscConfig``).  :class:`ClockProfileLO` duck-types that interface from a
pll_simulator clock profile (``export/clock_profile.py``: single-sideband
L(f) in dBc/Hz on a log grid), so a measured or exported PLL profile can
drive every element without touching polar_tx.

The L(f) curve goes in through ``psd``.  The profile's discrete ``spurs``
(reference and fractional spurs, ``(offset_hz, dbc)``) cannot go that way:
polar_tx synthesises the LO sample from the PSD with a random amplitude per
bin, and a spur is a sinusoid of KNOWN amplitude.  :meth:`ClockProfileLO.
spurs_at_carrier` converts the table to peak phase deviations at the carrier
and ``element.py`` applies them as a phase rotation of the element output,
start phase per spur from its own seed stream (invariant 5).

Sharing itself is polar_tx's ``lo_pn_seed`` mechanism: every element's
modulator gets the SAME integer, so they draw the identical LO sample while
their DTC edge jitter stays per element (see ``element.py``).

The chain from the profile to the carrier (cairn/fr2-floor-lo.md).  A
profile at f0 well below the carrier is read as a PLL retuned to
``f_in = fout / N`` followed by an integer x N multiplier, N the nearest
integer to fout / f0 -- a multiplier selects a harmonic, so there is no
x 2.8.  The retune scales the whole profile by (f_in / f0)^2 (assumed: all
this file knows of the PLL is its curve, and at a fixed reference both the
in-band and the oscillator noise go as the output frequency squared); the
multiplier is pll_simulator's (``export/clock_profile.py``): N^2 on the
curve plus an additive white floor up to f_in / 2, the floor alone above,
and the N - 1 / N + 1 harmonics as one phase-modulation pair at f_in.  The
floor and the harmonic rejection are config numbers with no measurement
behind them (source: assumed).  The spur OFFSETS are the profile's own: a
fractional-N PLL retuned to f_in has a different fractional word and
different spurs, and that frequency plan is not something a profile holds.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import numpy as np

from .vendor.polartx.vendor.pllsim.export.clock_profile import integer_multiplier, read_clock_profile


BUNDLED_PREFIX = "bundled:"


def bundled_dir() -> Path:
    return Path(str(resources.files("arraytx.data").joinpath("clock_profiles")))


def list_bundled() -> list[str]:
    """Names of the clock profiles shipped with the package."""
    return sorted(p.stem for p in bundled_dir().glob("*.yaml"))


def resolve_profile(spec: str, *, base_dir: str | Path | None = None) -> str:
    """``bundled:<name>`` -> the packaged file; a relative path -> relative to
    ``base_dir`` (the config file's directory) when given."""
    if spec.startswith(BUNDLED_PREFIX):
        name = spec[len(BUNDLED_PREFIX):]
        path = bundled_dir() / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"no bundled clock profile {name!r}; one of {list_bundled()}")
        return str(path)
    path = Path(spec)
    if not path.is_absolute() and base_dir is not None:
        path = Path(base_dir) / path
    return str(path)


@dataclass
class ClockProfileLO:
    """A pll_simulator clock profile as a polar_tx ``lo_pn`` object.

    ``fout_hz`` is the carrier the LO actually runs at.  When it is 1.5 x
    the profile's ``f0_hz`` or more, the LO is the PLL retuned to
    ``f_in_hz = fout / multiply_by`` behind an integer multiplier (module
    docstring); ``floor_dbchz`` is that multiplier's additive white L floor
    at the output and ``spur_rejection_db`` how far its N - 1 / N + 1
    harmonics sit below the carrier.  Closer than that, or below, there is
    no multiplier: the profile is retuned (or ideally divided) and S_phi
    scales by ``(fout / f0)^2``.  ``scale_to_fout=False`` uses the profile
    as it is.
    """
    path: str
    fout_hz: float | None = None
    scale_to_fout: bool = True
    floor_dbchz: float | None = None
    spur_rejection_db: float | None = None

    def __post_init__(self):
        self.path = resolve_profile(str(self.path))
        d = read_clock_profile(self.path)
        self.f0_hz = float(d["f0_hz"])
        self.f_grid = np.asarray(d["f_hz"], dtype=float)
        self.l_dbc = np.asarray(d["l_dbc_hz"], dtype=float)
        self.spurs = list(d["spurs"])
        self.source = d["source"]
        if self.f_grid.size < 2 or np.any(np.diff(self.f_grid) <= 0):
            raise ValueError(f"{self.path}: f_hz must be increasing")
        self.scale = 1.0
        #: the integer multiplier behind the PLL (1 = none) and the frequency the PLL runs at
        self.multiply_by = 1
        self.f_in_hz = self.f0_hz
        if self.scale_to_fout and self.fout_hz is not None:
            fout = float(self.fout_hz)
            self.scale = (fout / self.f0_hz) ** 2
            self.f_in_hz = fout
            n = int(np.floor(fout / self.f0_hz + 0.5))
            if n >= 2:
                if self.floor_dbchz is None or self.spur_rejection_db is None:
                    raise ValueError(
                        f"{self.path}: reading a {self.f0_hz / 1e9:.4g} GHz profile at {fout / 1e9:.4g} GHz takes a "
                        f"x{n} multiplier, which needs floor_dbchz and spur_rejection_db (element.lo.multiplier_*): "
                        "nothing here measures a multiplier, so there is no default")
                self.multiply_by = integer_multiplier(n)
                self.f_in_hz = fout / self.multiply_by
        #: double-sided S_phi of the multiplier's white floor at the carrier (0 without a multiplier)
        self._floor = 2.0 * 10.0 ** (float(self.floor_dbchz) / 10.0) if self.multiply_by > 1 else 0.0
        #: the PLL's curve ends here: the profile's own f0 / 2, and f_in / 2 behind a multiplier
        #: (offsets above belong to the neighbouring harmonic zone; nothing is extrapolated)
        self.f_curve_end_hz = min(self.f0_hz, self.f_in_hz) / 2.0 if self.multiply_by > 1 else self.f0_hz / 2.0

    @classmethod
    def from_config(cls, lo_cfg, fout_hz: float, path: str | None = None) -> "ClockProfileLO":
        """The LO a config's ``element.lo`` block describes at carrier
        ``fout_hz`` (``path`` overrides its ``clock_profile``): the one place
        the multiplier's numbers come from (invariant 1)."""
        return cls(path if path is not None else lo_cfg.clock_profile, fout_hz=float(fout_hz),
                   floor_dbchz=float(lo_cfg.multiplier_floor_dbchz),
                   spur_rejection_db=float(lo_cfg.multiplier_harmonic_rejection_db))

    @property
    def retune_db(self) -> float:
        """20 log10(f_in / f0): what retuning the PLL to f_in adds to its curve
        and its spurs (0 without a multiplier, where the whole scale is the retune)."""
        return float(20.0 * np.log10(self.f_in_hz / self.f0_hz)) if self.multiply_by > 1 else 0.0

    def describe(self) -> str:
        """The chain in words, for a banner or a report."""
        if self.multiply_by == 1:
            return (f"profile at {self.f0_hz / 1e9:.4g} GHz, scale {10 * np.log10(self.scale):+.2f} dB to the carrier "
                    "(no multiplier)")
        return (f"PLL retuned {self.f0_hz / 1e9:.4g} -> {self.f_in_hz / 1e9:.4g} GHz ({self.retune_db:+.2f} dB, assumed), "
                f"x{self.multiply_by} multiplier, floor {float(self.floor_dbchz):g} dBc/Hz and harmonics "
                f"-{float(self.spur_rejection_db):g} dBc at {self.f_in_hz / 1e9:.4g} GHz (both assumed); "
                "spur offsets are the profile's own")

    # polar_tx / pllsim duck typing -------------------------------------
    def leeson(self, name: str = "lo") -> "ClockProfileLO":
        return self

    def psd(self, f) -> np.ndarray:
        """Double-sided S_phi(f) [rad^2/Hz] at the carrier: 2 * 10^(L(f)/10),
        interpolated in (log f, dB) and held flat below the grid, times the
        scale to the carrier; behind a multiplier plus its white floor.
        Above the end of the PLL's curve (``f_curve_end_hz``) only the floor
        is left -- zero without a multiplier: the profile says nothing there."""
        f = np.asarray(f, dtype=float)
        fl = np.log10(np.maximum(f, self.f_grid[0]))
        l_db = np.interp(fl, np.log10(self.f_grid), self.l_dbc)
        s = 2.0 * 10.0 ** (l_db / 10.0) * self.scale
        return np.where(f > self.f_curve_end_hz, 0.0, s) + self._floor

    def rms_phase_rad(self, f_lo: float, f_hi: float, n: int = 4000, *,
                      flatten_below_hz: float | None = None) -> float:
        """rms phase error at the OUTPUT carrier (scaled) between two offsets,
        from the double-sided S_phi.  ``flatten_below_hz`` applies the
        locked-LO approximation polar_tx's DTC uses (PSD held flat below the
        loop bandwidth), so the number matches what the chain injects.
        Without a multiplier the integral stops where the profile does
        (f0 / 2); behind one it runs to ``f_hi``, on the floor."""
        f = np.geomspace(max(f_lo, self.f_grid[0]), f_hi if self.multiply_by > 1 else min(f_hi, self.f0_hz / 2), n)
        if f.size < 2 or f[-1] <= f[0]:
            return 0.0
        fe = f if flatten_below_hz is None else np.maximum(f, flatten_below_hz)
        trap = getattr(np, "trapezoid", None) or np.trapz    # numpy 1.x has only trapz
        return float(np.sqrt(trap(self.psd(fe), f)))

    # spurs ----------------------------------------------------------------
    def spurs_at_carrier(self) -> list[tuple[float, float]]:
        """``(offset_hz, peak_phase_rad)`` per spur at the OUTPUT carrier.

        The profile's ``dbc`` is the single-sideband spur level at its own
        f0 (pll_simulator's ``20 log10(dphi * mag / 2)``, the same reading
        Halo's ``tx/clock.py`` takes): a sinusoidal phase modulation of peak
        ``a`` rad puts first-order sidebands at 20 log10(a / 2) dBc for small
        ``a``, so a = 2 * 10^(dbc / 20).  The retune and the multiplier
        scale the phase by fout / f0 (sqrt of the PSD scale); the offset does
        not move.  Entries are returned in the profile's order.  These are
        the PLL's spurs only: the multiplier's own harmonic leakage is
        ``harmonic_leak``."""
        out = []
        for row in self.spurs:
            f, dbc = (row["f_hz"], row["dbc"]) if isinstance(row, dict) else row
            out.append((float(f), 2.0 * 10.0 ** (float(dbc) / 20.0) * float(np.sqrt(self.scale))))
        return out

    def harmonic_leak(self) -> tuple[float, float] | None:
        """``(offset_hz, peak_phase_rad)`` of the multiplier's N - 1 / N + 1
        harmonics, or None without a multiplier: one phase-modulation pair at
        f_in, ``spur_rejection_db`` below the carrier (pll_simulator's
        ``multiply_spurs``; partly amplitude in reality, treated as phase).
        f_in is GHz away: a simulation grid narrower than 2 f_in cannot
        hold it, and ``element.py`` injects it only when the grid can."""
        if self.multiply_by == 1:
            return None
        return float(self.f_in_hz), 2.0 * 10.0 ** (-float(self.spur_rejection_db) / 20.0)

    def spur_rms_rad(self, f_lo: float = 0.0, f_hi: float = np.inf) -> float:
        """rms phase of the spurs with offsets in [f_lo, f_hi] at the carrier:
        sqrt(sum a^2 / 2) -- the number a small-angle EVM estimate uses."""
        return float(np.sqrt(sum(a * a / 2.0 for f, a in self.spurs_at_carrier() if f_lo <= f <= f_hi)))

    def integrated_jitter_s(self, f_lo: float, f_hi: float, n: int = 4000) -> float:
        """rms jitter of the PROFILE (at its own f0, no multiplier floor) between two offsets."""
        f = np.geomspace(max(f_lo, self.f_grid[0]), min(f_hi, self.f0_hz / 2), n)
        if f.size < 2 or f[-1] <= f[0]:
            return 0.0
        s = 2.0 * 10.0 ** (np.interp(np.log10(f), np.log10(self.f_grid), self.l_dbc) / 10.0)
        trap = getattr(np, "trapezoid", None) or np.trapz
        return float(np.sqrt(trap(s, f))) / (2 * np.pi * self.f0_hz)


def spur_phase_rad(t_s: np.ndarray, spurs: list[tuple[float, float]], start_phases_rad) -> np.ndarray:
    """phi(t) = sum_i a_i sin(2 pi f_i t + psi_i): the LO phase the spur table
    adds, for ``spurs`` as ``spurs_at_carrier`` gives them."""
    t = np.asarray(t_s, dtype=float)
    phi = np.zeros(t.shape)
    for (f, a), psi in zip(spurs, start_phases_rad):
        phi += a * np.sin(2.0 * np.pi * f * t + float(psi))
    return phi
