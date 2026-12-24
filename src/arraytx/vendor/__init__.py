"""Adapted copies of the sibling libraries arraytx builds on.

This tree is a VERIFIABLE COPY, not a fork (polar_tx CONTRIBUTING 3): every
file carries an attribution header naming its upstream repository, commit and
path, and ``tools/vendor_check.py --strict`` re-derives the relationship on
every CI run.  Code outside this tree imports only through
``arraytx.vendor.polartx...``.

Pins
----
* ``polartx/`` — polar_tx @ ``bc186403bb78fcb0ee46eaf85e550927ec1abb3d`` (polar_tx
  ``main``, its #39), ``src/polartx`` minus its GUI surface (``guiutil.py``,
  ``appbridge.py``, ``guispec.py``, ``webhost.py``, ``webui/``) and the
  ``py.typed`` packaging marker (meaningful only at the root of polar_tx's own
  distribution).  No non-GUI module imports the GUI surface (only two comments
  name ``guiutil``).  Everything else is verbatim, package ``__init__``
  included.  polar_tx's own nested vendor tree comes along unchanged, with
  ITS attribution headers, and is checked against ITS upstreams:
  - ``polartx/vendor/padpd/`` — PA_DPD @ ``a9220d68fa3c0ca8fe2e58ce1efe25dccb3d7a89``,
    one commit for the whole tree since polar_tx 83a02b5 (it was 44cbcb3 with
    ``pa/thermal.py`` and ``gain_modulation.py`` at 08b9725);
    ``pa/presets.py`` is polar_tx's extraction (manifest-pinned);
  - ``polartx/vendor/pllsim/`` — pll_simulator @ ``59c3adf``, the whole tree
    (polar_tx's C5: ``arch/adpll.py`` is polar_tx's extension of upstream's
    kernel -- ``mod_freq_dp`` and the ``dp_cal`` step kernel -- and
    ``arch/frac.py`` its extraction of ``FracConfig``; both manifest-pinned,
    no pin held back any more).  Since 59c3adf ``analyze()`` reports the
    continuous-time output and gives the reference-rate record beside it as
    ``pn_sampled``.  ``core/jit.py`` uses numba when it is
    installed and falls back to plain Python otherwise; arraytx builds no
    ADPLL chain, so neither path runs here.
* ``polartx/vendor/pllsim/export/clock_profile.py`` — pll_simulator @
  ``59c3adfd917bc65241afce33e3e2f7e438ac027e``, the same commit as the rest of
  the nested pllsim tree.  polar_tx does not vendor pllsim's ``export``
  package; this one file is taken and placed inside the nested tree so its
  ``..core`` relative imports resolve.  The ``export/__init__.py`` is
  arraytx's.

Local changes
-------------
None in any ``.py`` body.  The only arraytx-authored lines are the two-line
attribution headers on polar_tx's own files and the ``export/__init__.py``
above.  A change to a vendored body goes upstream first, then gets
re-vendored; if it cannot, it is declared in ``tools/vendor_manifest.json``
with a reason, or it does not happen.
"""
