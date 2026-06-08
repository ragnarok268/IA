#!/usr/bin/env sh
if command -v ia >/dev/null 2>&1; then
  ia check
elif [ -n "${PYTHONPATH:-}" ]; then
  python -m ia.cli check
else
  echo 'IA is not installed and PYTHONPATH is not set.' >&2
  exit 2
fi
