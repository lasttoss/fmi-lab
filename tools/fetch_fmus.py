#!/usr/bin/env python3
"""Download the pinned reference FMUs used by the examples and tests.

FMUs are NOT vendored in git: they are build artifacts. We pin the release and
verify the archive checksum so a changed upstream cannot silently alter results.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

RELEASE = "v0.0.42"
URL = f"https://github.com/modelica/Reference-FMUs/releases/download/{RELEASE}/Reference-FMUs.zip"
SHA256 = "b6b4a195b9c0f6bdd3459cd949cbb35fc21ee2049d6dab4cb7a3ba7da63b1e97"
WANTED = ("2.0/BouncingBall.fmu", "2.0/Dahlquist.fmu")
DEST = Path(__file__).resolve().parent.parent / "fmus" / "2.0"


def main() -> int:
    archive = Path("/tmp") / f"Reference-FMUs-{RELEASE}.zip"
    if not archive.exists():
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, archive)

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != SHA256:
        print(f"checksum mismatch\n expected {SHA256}\n got      {digest}", file=sys.stderr)
        return 1

    DEST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        for name in WANTED:
            target = DEST / Path(name).name
            target.write_bytes(zf.read(name))
            print(f"ok {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
