# Bundled clock profiles

Every file here was written by pll_simulator's own exporter at the pinned
commit (`pllsim export <preset> --clock-profile`, pll_simulator@59c3adfd917b,
linear model); the `source:` line inside each file says so.  They are the
library's 18 presets as shipped, not measurements: `source: survey` in the
sense of "pll_simulator's published preset", with the preset name as the
reference.  Nothing was edited after export.

The data pin is its own: it does not follow the pin of the vendored
pll_simulator *code* (`tools/vendor_manifest.json`), and an upstream change
to the linear model does not reach these files until they are exported
again.  Until 2026-12-16 they were the 00e48a2f6f7c exports, which carried
a 1 % DTC gain-error allowance that pll_simulator has since withdrawn (its
#90): seven of the 18 changed on re-export, the fractional spurs by about
70 dB (`cairn/fr2-floor-lo.md`).  Until 2026-12-24 they were the d13e8d33bf1f
exports: 14 of the 18 changed on re-export -- the filter resistors' noise
(its #95, up to 0.24 dB), an oscillator that integrates its control voltage
(its #99, the two `sspll_19p2m` curves by -1.3 ... +3.7 dB) and an ADPLL
`analyze()` that reports the continuous-time output (its #104: the two stock
ADPLLs read 30-35 dB lower at 100-400 MHz offset, where the old export
carried images of the in-band noise).

Two file names are older than their presets: `adpll_100m_10g` and
`adpll_bb_100m_10g` are pll_simulator's `adpll_100m_10p05g` and
`adpll_bb_100m_10p05g` (renamed upstream, the old names kept as aliases
there; the oscillator is at 10.0503 GHz).  The files keep the old names so
that `bundled:adpll_100m_10g` in a saved config still resolves; their
`source:` line names the preset as upstream now does.

To refresh: run the exporter for each
preset at the new commit, record the fingerprint before and after, and
update the commit in `tests/test_lo_profiles.py`.

Use one with `element.lo.clock_profile: "bundled:<preset>"`.  At the
standard's 28 GHz carrier the profile is read as that PLL retuned to
28 GHz / N behind an integer x N multiplier, N the nearest integer to
28 GHz / f0 (`arraytx.lo`): the retune (assumed to scale the curve by the
frequency ratio squared) and the multiplier together are the familiar
`(28 GHz / f0)^2`, plus the multiplier's own floor and harmonic leakage
(`element.lo.multiplier_*`, both assumed).  The spur offsets stay the
preset's: a retuned fractional-N loop would have other spurs, and that
frequency plan is not in these files.
