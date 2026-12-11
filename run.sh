#!/bin/bash
set -euo pipefail

if [ "$#" -eq 0 ]; then
  python3 -m unittest discover -s tests -v
else
  python3 -m src.cli "$@"
fi
