#!/usr/bin/env python3
import os
import sys
from subprocess import call

SNAP = os.environ.get("SNAP")
SNAP_DATA = os.environ.get("SNAP_DATA")

if __name__ == "__main__":
    if os.getuid() != 0:
        print("This script must be run by root")
        sys.exit()
    # Change to a directory accessible within snap confinement
    # to prevent subprocesses (e.g. find) from failing to restore
    # their initial working directory.
    if SNAP_DATA:
        os.chdir(SNAP_DATA)
    call(
        [f"{SNAP}/bin/fiduswriter"]
        + sys.argv[1:]
        + ["--pythonpath", SNAP_DATA]
    )
