#!/bin/bash
set -euo pipefail

MIN_MAJOR="${MIN_MAJOR:-3}"
MIN_MINOR="${MIN_MINOR:-11}"

if python3 -c "import sys; sys.exit(0 if sys.version_info >= ($MIN_MAJOR, $MIN_MINOR) else 1)"; then
    echo "OK: python3 is $(python3 -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])') (need >= $MIN_MAJOR.$MIN_MINOR)"
else
    echo "ERROR: python3 is too old: $(python3 --version). Need >= $MIN_MAJOR.$MIN_MINOR" >&2
    exit 1
fi