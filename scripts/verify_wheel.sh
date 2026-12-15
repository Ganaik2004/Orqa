#!/usr/bin/env bash
# Install the built wheel into a brand-new venv and run the tests against it, not against the source folder.
set -euo pipefail
WHEEL_DIR="${WHEEL_DIR:-dist}"
CHECK_VENV="${CHECK_VENV:?CHECK_VENV is not set}"

shopt -s nullglob
wheels=("$WHEEL_DIR"/*.whl)
if [ "${#wheels[@]}" -ne 1 ]; then
  echo "ERROR: expected exactly 1 wheel in $WHEEL_DIR, found ${#wheels[@]}" >&2
  exit 1
fi

python3 -m venv --clear "$CHECK_VENV"
"$CHECK_VENV/bin/pip" install --quiet -c constraints.txt "${wheels[0]}" pytest

# Prove the tests will import the INSTALLED wheel, not ./src
where="$("$CHECK_VENV/bin/python" -c 'import orqa; print(orqa.__file__)')"
case "$where" in
  "$CHECK_VENV"/*) echo "OK: orqa is imported from the wheel: $where" ;;
  *) echo "ERROR: orqa is imported from $where, not from the wheel" >&2; exit 1 ;;
esac

"$CHECK_VENV/bin/orqa" --version
"$CHECK_VENV/bin/pytest" -q -p no:cacheprovider tests