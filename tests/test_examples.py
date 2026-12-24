"""Every example runs at smoke size and writes its plot."""
import glob
import inspect
import os
import subprocess
import sys

import pytest

EXAMPLES = sorted(glob.glob("examples/ex*.py"))


def test_the_examples_are_numbered_without_gaps():
    assert [os.path.basename(p)[:4] for p in EXAMPLES] == [f"ex{i:02d}" for i in range(len(EXAMPLES))]
    assert len(EXAMPLES) >= 6


def test_the_examples_grid_is_one_value_for_every_topology(monkeypatch):
    """examples/_common.study_config puts a config on STUDY_OS whatever chain the
    example then builds: the outphasing chain and the RF-DAC hold the polar
    chain's 4x clock, so they are read on the same grid (until 2026-12-24 the
    outphasing rows of ex12 / ex13 stayed at os 4).  Only ex00 (the polar_tx
    anchor) and ex22 (it sweeps the grid) load a config themselves.
    Break-check: a topology switch back in study_config, or ex12 loading its
    config directly, turns this red."""
    monkeypatch.syspath_prepend("examples")
    import _common
    cfg = _common.study_config("configs/fr2_4el_survey.yaml")
    assert cfg.sim.oversampling == _common.STUDY_OS == 16
    assert list(inspect.signature(_common.study_config).parameters) == ["path"]
    direct = [os.path.basename(p)[:4] for p in EXAMPLES if "load_config(" in open(p, encoding="utf-8").read()]
    assert direct == ["ex00", "ex22"]


@pytest.mark.examples
@pytest.mark.parametrize("path", EXAMPLES, ids=[os.path.basename(p) for p in EXAMPLES])
def test_example_runs_in_smoke_mode(path):
    env = dict(os.environ, ARRAYTX_SMOKE="1", MPLBACKEND="Agg")
    r = subprocess.run([sys.executable, path], capture_output=True, text=True, timeout=600, env=env)
    assert r.returncode == 0, r.stdout[-2000:] + "\n" + r.stderr[-2000:]
    assert "engine:" in r.stdout and "不能背书" in r.stdout, "every example prints its engine and the disclaimer"
    assert "plots ->" in r.stdout
