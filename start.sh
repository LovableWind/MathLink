#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ -e .venv/bin/python ] || python3.12 -m venv .venv
.venv/bin/python -B bootstrap.py
exec .venv/bin/python -B run.py
