"""Tests for the FMI driver. Run: python3 -m unittest discover -s tests -v"""

from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np

from fmilab import run
from fmilab.runner import describe, parameter_names

FMU_DIR = Path(__file__).resolve().parent.parent / "fmus" / "2.0"
BALL = FMU_DIR / "BouncingBall.fmu"
DAHL = FMU_DIR / "Dahlquist.fmu"


def require(*paths: Path) -> None:
    if not all(p.exists() for p in paths):
        raise unittest.SkipTest(f"missing FMUs in {FMU_DIR}; run: python3 tools/fetch_fmus.py")


class TestSwap(unittest.TestCase):
    def test_one_driver_two_models(self) -> None:
        require(BALL, DAHL)
        ball = run(BALL, stop=3.0, step=0.1)
        dahl = run(DAHL, stop=3.0, step=0.1)
        self.assertEqual(ball.outputs, ("h", "v"))
        self.assertEqual(dahl.outputs, ("x",))
        self.assertEqual(ball.fmi_version, "2.0")
        self.assertEqual(ball.steps, 31)
        self.assertEqual(dahl.steps, 31)
        self.assertAlmostEqual(float(ball.time[-1]), 3.0, places=9)

    def test_deterministic(self) -> None:
        require(BALL)
        a = run(BALL, stop=1.0, step=0.05)
        b = run(BALL, stop=1.0, step=0.05)
        np.testing.assert_array_equal(a.values, b.values)


class TestParameters(unittest.TestCase):
    def test_parameter_changes_trajectory(self) -> None:
        require(BALL)
        low = run(BALL, stop=3.0, step=0.1, params={"e": 0.5})
        high = run(BALL, stop=3.0, step=0.1, params={"e": 0.9})
        self.assertFalse(np.allclose(low.values, high.values))

    def test_out_of_range_rejected_by_model(self) -> None:
        require(BALL)
        with self.assertRaises(ValueError):
            run(BALL, stop=1.0, step=0.1, params={"e": 0.2})

    def test_unknown_parameter_rejected(self) -> None:
        require(BALL)
        self.assertIn("e", parameter_names(describe(BALL)))
        with self.assertRaises(ValueError):
            run(BALL, stop=0.1, step=0.1, params={"not_a_parameter": 1.0})


class TestInvariants(unittest.TestCase):
    def test_time_is_monotonic(self) -> None:
        require(BALL)
        s = run(BALL, stop=2.0, step=0.1)
        self.assertTrue(np.all(np.diff(s.time) > 0))

    def test_wall_time_reported(self) -> None:
        require(BALL)
        s = run(BALL, stop=1.0, step=0.1)
        self.assertGreater(s.wall_ms, 0.0)
        self.assertEqual(s.summary()["steps"], 11)


if __name__ == "__main__":
    unittest.main()
