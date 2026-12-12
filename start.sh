#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if [ ! -e .venv/openpresence-core.ready ]; then
  .venv/bin/python -m pip install -r requirements.txt
  touch .venv/openpresence-core.ready
fi
exec .venv/bin/python run.py "$@"
