"""Printing helpers: the engine line every example prints, the disclaimer
that goes with an engine and grid whose numbers are not evidence (and
why), and small tables."""
from __future__ import annotations

from typing import Iterable

#: every disclaimer carries this phrase; tests and the page look for it
NOT_EVIDENCE = "不能背书"

#: grid samples per update of the polar element's clock at which ex22 (reading P,
#: clock at 4 x the FFT rate) found ACLR1 / ACLR2, scalar and per-tone EVM and the
#: visible-band mask converged: os 16, within 0.15 dB of os 32 on every one of them
#: (polar_tx's grid.CONVERGED_HOLD is the same 4; tests/test_metrics.py holds that)
CONVERGED_HOLD = 4

#: why a run's numbers are not evidence, per engine and grid (cairn/dtc-openloop-grid.md)
DISCLAIMERS = {
    "response": ("线性化引擎，不能背书：杂散 / 互调结论只做趋势比较 "
                 "(linearised engine: spur / IM conclusions are trend-only, not evidence)"),
    "dtc_openloop": ("采样网格未收敛（每次更新 < 4 个网格点，即 4× 时钟上 os < 16；ex22：ACLR1 偏保守 0.3–0.5 dB、"
                     "ACLR2 偏保守约 2.1 dB、可见带模板偏保守 0.4–0.6 dB，可作上界；scalar EVM 少算保持下垂，偏乐观至多 0.5 dB；"
                     "看不到时钟镜像；per-tone EVM 已收敛），不能背书：杂散 / 模板结论只做趋势比较 "
                     "(grid not converged, < 4 grid samples per update: ACLR and mask read pessimistic, scalar EVM "
                     "optimistic, per-tone EVM converged; spur / mask conclusions are trend-only, not evidence)"),
    # outphasing: on the polar chain's plan and 4x clock since polar_tx's nr_outphasing; its own
    # numbers for an unconverged grid (ex22 Part D, os 4 against os 16, 24 cases)
    "dtc_openloop_outphasing": ("outphasing 链采样网格未收敛（每次更新 < 4 个网格点，即 4× 时钟上 os < 16；ex22 Part D：ACLR1 偏保守 0.4–0.7 dB、"
                                "ACLR2 偏保守 2.1–2.5 dB、可见带模板偏保守 0.3–3.1 dB，可作上界；scalar EVM 偏乐观至多 0.9 dB；"
                                "看不到时钟镜像；per-tone EVM 已收敛），不能背书：杂散 / 模板结论只做趋势比较 "
                                "(outphasing chain, grid not converged, < 4 grid samples per update: ACLR and mask read "
                                "pessimistic, scalar EVM optimistic; spur / mask conclusions are trend-only, not evidence)"),
    # a dtc_openloop chain of a topology ex22 never swept: nothing clears it
    "dtc_openloop_unchecked": ("这个拓扑的 dtc_openloop 链没有做过网格收敛验证（ex22 只验了 polar 与 outphasing），不能背书：杂散 / 模板结论只做趋势比较 "
                               "(no grid-convergence check for this topology's dtc_openloop chain: trend-only, not evidence)"),
    # RF-DAC: disclaimed for its model, whatever the grid says (the project owner's decision, 2026-12-24)
    "rfdac": ("RF-DAC 模型只有失配、没有压缩（模型的限制，与网格无关；4× 时钟上的网格收敛见 ex22 Part D），不能背书：杂散 / 互调结论只做趋势比较 "
              "(RF-DAC model has mismatch only -- a limit of the model, not of the grid: spur / IM conclusions are "
              "trend-only, not evidence)"),
    "full_span": ("全幅模板（sem_full）：时钟镜像未滤波（没有输出滤波器模型），镜像电平 os 16 → 32 还动 0.56 dB，不能背书 "
                  "(full-span mask: the clock images are unfiltered and still move 0.56 dB from os 16 to 32, not evidence)"),
}
#: kept for callers that print the generic wording
DISCLAIMER = DISCLAIMERS["response"]
#: what a converged run's engine line says instead of the grid disclaimer, per topology.  The outphasing
#: chain is cleared by the rule the project owner set on 2026-12-24 (cairn/dtc-openloop-grid.md): the
#: noise-on readings of ex22 Part D decide; the four noise-off per-element-DPD readings that leave
#: tolerance do not count, because the same predistorter carried across the grids converges (Part D2)
CONVERGED_NOTES = {
    "polar": ("采样网格已收敛（每次更新 ≥ 4 个网格点；ex22：ACLR、scalar / per-tone EVM、可见带模板 os 32 与 os 16 差 ≤ 0.15 dB）"
              " (grid converged, >= 4 grid samples per update: ACLR, EVM and the visible-band mask, ex22)"),
    "outphasing": ("采样网格已收敛（每次更新 ≥ 4 个网格点；ex22 Part D：噪声开的 84 项读数 os 32 与 os 16 差 ≤ 0.20 dB；"
                   "噪声关 + 每单元 DPD 的 ACLR2 / 可见带模板差到 0.41 dB，是 DPD 的拟合落点——同一预失真器下 ≤ 0.11 dB，按口径不计）"
                   " (grid converged, >= 4 grid samples per update: the noise-on readings of ex22 Part D; the noise-off "
                   "per-element-DPD readings move up to 0.41 dB with where the fit lands, not with the grid)"),
}
#: the polar chain's note, for callers that print it
CONVERGED_NOTE = CONVERGED_NOTES["polar"]
#: topology -> the disclaimer its dtc_openloop chain carries below CONVERGED_HOLD; a topology not here is never cleared
GRID_DISCLAIMER = {"polar": "dtc_openloop", "outphasing": "dtc_openloop_outphasing"}


def disclaimer_for(mode: str, topology: str, hold: int | None) -> str | None:
    """The disclaimer one engine's run needs for its ACLR / EVM / visible-band
    mask readings, or None when they are evidence.  ``hold`` is the grid
    samples per update of the element clock (``ArraySim.hold``; None =
    unknown, treated as not converged).  Only what ex22 checked is cleared:
    dtc_openloop on the polar chain (Part A) and on the outphasing chain
    (Part D, by the rule of 2026-12-24 -- ``CONVERGED_NOTES``), the clock
    held >= CONVERGED_HOLD samples (os >= 16).  The RF-DAC is disclaimed for
    its model on every grid.  The full-span mask is not cleared on any grid
    (``engine_line`` says so)."""
    if mode == "dtc_openloop":
        key = GRID_DISCLAIMER.get(topology)
        if key is None:
            return DISCLAIMERS["dtc_openloop_unchecked"]
        if hold is None or hold < CONVERGED_HOLD:
            return DISCLAIMERS[key]
        return None
    return DISCLAIMERS.get(mode)


def engine_line(modes: Iterable[str], topology: str, oversampling: int | None = None,
                hold: int | None = None) -> str:
    """One line naming the phase-modulation engine(s) the run used and the
    grid, with the reason its numbers are not evidence when they are not
    (``disclaimer_for``).  A converged run says so, and that its full-span
    mask still is not evidence (the clock images are unfiltered)."""
    modes = sorted(set(str(m) for m in modes))
    grid = "" if oversampling is None else f", os {int(oversampling)}"
    if hold is not None and hold > 1:
        grid += f", {int(hold)} grid samples per update"
    s = f"engine: {', '.join(modes) or 'n/a'} (topology {topology}{grid})"
    notes = [d for d in dict.fromkeys(disclaimer_for(m, topology, hold) for m in modes) if d]
    if notes:
        s += " — " + " / ".join(notes)
    elif "dtc_openloop" in modes:
        s += " — " + CONVERGED_NOTES[topology] + " / " + DISCLAIMERS["full_span"]
    return s


def table(rows: list[dict], columns: list[str] | None = None, fmt: str = "{:>10}") -> str:
    """Fixed-width text table from dict rows (numbers to 2 decimals)."""
    if not rows:
        return "(empty)"
    cols = columns or list(rows[0].keys())

    def cell(v):
        if isinstance(v, float):
            return f"{v:.2f}"
        return str(v)
    widths = {c: max(len(c), *(len(cell(r.get(c, ""))) for r in rows)) for c in cols}
    line = "  ".join(c.rjust(widths[c]) for c in cols)
    out = [line, "  ".join("-" * widths[c] for c in cols)]
    for r in rows:
        out.append("  ".join(cell(r.get(c, "")).rjust(widths[c]) for c in cols))
    return "\n".join(out)
