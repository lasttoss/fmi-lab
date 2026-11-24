"""Run any FMI 1.0/2.0/3.0 model through one unchanged driver.

The point of this module is the "swappable box" contract: a simulation model is
shipped as an .fmu archive that declares its own outputs and parameters, so the
caller never edits code when the model changes.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from fmpy import read_model_description, simulate_fmu
from fmpy.fmi1 import FMICallException
from fmpy.model_description import ModelDescription


@dataclass
class Series:
    """Time series produced by one simulation run."""

    model: str
    fmi_version: str
    outputs: Sequence[str]
    time: np.ndarray
    values: np.ndarray
    wall_ms: float
    params: Mapping[str, float] = field(default_factory=dict)

    @property
    def steps(self) -> int:
        return int(self.time.size)

    def summary(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "fmi_version": self.fmi_version,
            "outputs": list(self.outputs),
            "steps": self.steps,
            "t_end": float(self.time[-1]),
            "wall_ms": round(self.wall_ms, 2),
            "params": dict(self.params),
            "last": {k: round(float(v), 4) for k, v in zip(self.outputs, self.values[-1])},
        }


def describe(fmu_path: str | Path) -> ModelDescription:
    return read_model_description(str(fmu_path))


def output_names(md: ModelDescription) -> list[str]:
    return [v.name for v in md.modelVariables if v.causality == "output"]


def parameter_names(md: ModelDescription) -> list[str]:
    return [v.name for v in md.modelVariables if v.causality == "parameter"]


def run(
    fmu_path: str | Path,
    stop: float = 3.0,
    step: float = 0.1,
    params: Mapping[str, float] | None = None,
) -> Series:
    """Simulate one FMU. Unknown parameter names raise instead of being ignored."""
    fmu_path = Path(fmu_path)
    md = describe(fmu_path)
    params = dict(params or {})

    known = set(parameter_names(md))
    unknown = set(params) - known
    if unknown:
        raise ValueError(f"{md.modelName}: unknown parameters {sorted(unknown)}; known={sorted(known)}")

    names = output_names(md)
    if not names:
        raise ValueError(f"{md.modelName}: model declares no outputs")

    started = time.perf_counter()
    try:
        result = simulate_fmu(
        str(fmu_path),
            model_description=md,
            stop_time=stop,
            output_interval=step,
            start_values=params,
            validate=False,
        )
    except FMICallException as exc:
        # The model itself rejects the input (e.g. a declared range check).
        raise ValueError(f"{md.modelName}: rejected input {params or '{}'} ({exc})") from exc
    wall_ms = (time.perf_counter() - started) * 1000.0

    values = np.column_stack([result[n] for n in names])
    return Series(
        model=md.modelName,
        fmi_version=str(md.fmiVersion),
        outputs=tuple(names),
        time=result["time"],
        values=values,
        wall_ms=wall_ms,
        params=params,
    )


def run_many(paths: Sequence[str | Path], **kwargs: Any) -> list[Series]:
    """Same driver, many models - the swap test."""
    return [run(p, **kwargs) for p in paths]
