# fmi-lab

Run any Functional Mock-up Unit (FMU) through **one unchanged driver**, and expose it over HTTP.

The point is the contract, not the physics: a simulation model ships as an `.fmu` archive that
declares its own outputs and parameters, so swapping the model never touches the caller's code.
FMUs are not vendored — they are downloaded from a pinned release and checked by SHA-256.

## Measured on this machine

Python 3.12.3, `fmpy 0.3.32`, no Docker, no GPU, 2 reference models from `modelica/Reference-FMUs`
v0.0.42, 31 output steps over 3 s of simulated time:

```
BouncingBall  FMI 2.0  outputs=[h, v]  steps=31  wall ≈ 5 ms
Dahlquist     FMI 2.0  outputs=[x]     steps=31  wall ≈ 5 ms
test suite    12 tests                 wall ≈ 0.6 s
```

**What this does not prove:** these are toy models with a handful of states. The timings say
nothing about a real production line model with queues, resources and hours of horizon.

## Usage

```bash
pip install -r requirements.txt
make fmus     # download 2 reference FMUs, verify sha256, extract to fmus/2.0/
make test     # 12 tests
make demo     # same driver, two different models
make api      # HTTP server on 127.0.0.1:8080
```

```bash
curl -s localhost:8080/health
curl -s -X POST localhost:8080/simulate \
  -H 'Content-Type: application/json' \
  -d '{"model":"BouncingBall","stop":1.0,"step":0.25,"params":{"e":0.6}}'
```

Response: `model`, `fmi_version`, `outputs`, `steps`, `t_end`, `wall_ms`, `params`, `last`,
plus the full `time` and `values` series. Invalid input returns HTTP 400 with a reason —
including input the **model itself** rejects (e.g. `e` outside its declared `[0.5, 1]` range).

## Layout

```
fmilab/runner.py    run an FMU, auto-detect FMI 1.0/2.0/3.0, report wall time
fmilab/api.py       stdlib HTTP wrapper (no framework, small image)
tools/fetch_fmus.py pinned download + checksum, refuses a changed upstream
examples/swap_models.py  same driver, two models, zero code change
tests/              12 tests: swap, determinism, parameter effects, HTTP contract
```

## Design rules

1. **Unknown parameter names raise.** Silently ignoring a typo turns a wrong answer into a plausible one.
2. **Model-declared range checks are surfaced, not swallowed.** A rejected input is a `ValueError`, mapped to 400.
3. **FMUs are pinned by checksum.** A model is a build artifact; if it changes, results change.
4. **Wall time is always reported.** A number whose cost you did not measure is not evidence.

## Prior art, verified 2026-11-24

[OpenTwins](https://github.com/ertis-research/opentwins) (Apache-2.0, 284★, UPM) uses
Eclipse Ditto + Hono + InfluxDB + Telegraf + Grafana and embeds Unity WebGL in a Grafana panel.
Two facts from their own repo at that date: their FMI service is documented as "currently being
tested" (`ertis-research/opentwins-fmi-2.0`, 0★), and the `unity-plugin-for-grafana` repository
referenced by their docs returns 404. Their architecture doc is worth reading; their FMI path is
not reproducible from public code — hence this lab.

## Provenance

Reference FMUs: [modelica/Reference-FMUs](https://github.com/modelica/Reference-FMUs) v0.0.42,
**2-Clause BSD** (`LICENSE.txt` in that repository). Archive SHA-256 pinned in `tools/fetch_fmus.py`.
This repository's own code: MIT (see `LICENSE`).

## Non-goals

- Not a digital-twin platform. No state store, no MES/PLC connector, no 3D viewer.
- Not a calibration tool. Feeding measured shop-floor parameters into a model is a separate problem.
