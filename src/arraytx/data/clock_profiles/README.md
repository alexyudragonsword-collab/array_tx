# Bundled clock profiles

Every file here was written by pll_simulator's own exporter at the pinned
commit (`pllsim export <preset> --clock-profile`, pll_simulator@00e48a2f6f7c,
linear model); the `source:` line inside each file says so.  They are the
library's 18 presets as shipped, not measurements: `source: survey` in the
sense of "pll_simulator's published preset", with the preset name as the
reference.  Nothing was edited after export.

Use one with `element.lo.clock_profile: "bundled:<preset>"`.  At the
standard's 28 GHz carrier the profile is read as that PLL retuned to
28 GHz / N behind an integer x N multiplier, N the nearest integer to
28 GHz / f0 (`arraytx.lo`): the retune (assumed to scale the curve by the
frequency ratio squared) and the multiplier together are the familiar
`(28 GHz / f0)^2`, plus the multiplier's own floor and harmonic leakage
(`element.lo.multiplier_*`, both assumed).  The spur offsets stay the
preset's: a retuned fractional-N loop would have other spurs, and that
frequency plan is not in these files.
