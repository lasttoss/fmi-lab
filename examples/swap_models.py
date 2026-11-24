#!/usr/bin/env python3
"""Same driver, two different physics models, no code change between runs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fmilab import run
from fmilab.runner import parameter_names, describe

FMU_DIR = Path(__file__).resolve().parent.parent / "fmus" / "2.0"


def main() -> None:
    targets = [
        (FMU_DIR / "BouncingBall.fmu", {"e": 0.7}),
        (FMU_DIR / "Dahlquist.fmu", {}),
    ]
    for path, params in targets:
        md = describe(path)
        print(f"\n{md.modelName}  FMI {md.fmiVersion}  parameters={parameter_names(md)}")
        s = run(path, stop=3.0, step=0.1, params=params)
        print(f"  outputs={list(s.outputs)}  steps={s.steps}  wall={s.wall_ms:.0f} ms")
        print(f"  t[0]  = {[round(float(x), 4) for x in s.values[0]]}")
        print(f"  t[-1] = {[round(float(x), 4) for x in s.values[-1]]}")


if __name__ == "__main__":
    main()
