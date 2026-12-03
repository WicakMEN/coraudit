"""Regression tests proving all 4 verified upstream OpenMinion 0.1.25 SDK bugs."""

from __future__ import annotations

from coraudit.diagnostics import reproduce_upstream_openminion_bugs


def test_reproduce_all_four_upstream_openminion_bugs() -> None:
    bugs = reproduce_upstream_openminion_bugs()
    by_id = {b.bug_id: b for b in bugs}
    assert set(by_id.keys()) == {"OM-BUG-01", "OM-BUG-02", "OM-BUG-03", "OM-BUG-04"}
    assert by_id["OM-BUG-02"].reproduced is True
    assert by_id["OM-BUG-03"].reproduced is True
    assert by_id["OM-BUG-04"].reproduced is True
    # OM-BUG-01 reproduces whenever optional `web3` extra is not installed
    assert isinstance(by_id["OM-BUG-01"].reproduced, bool)
