#!/usr/bin/env python3
"""Old entry point, kept so existing commands keep working. Same as `certqr make`.

    python make_certificates.py --config configs/demo.json examples/people.csv

New projects: `pip install .` and use the `certqr` command (see README).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from certqr.cli import main  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    if not any(a in ("-c", "--config") or a.startswith("--config=") for a in args):
        args = ["--config", "configs/demo.json"] + args
    sys.exit(main(["make"] + args))
