#!/usr/bin/env bash
# smoke_test.sh - prove that the release behind "current" is the build we just
# deployed, is intact, and really starts. Read-only: it changes nothing.
set -euo pipefail

: "${DEPLOY_ROOT:?DEPLOY_ROOT is required}"
: "${BUILD_NUMBER:?BUILD_NUMBER is required}"
LIMIT="${SMOKE_TIMEOUT:-30}"

fail() { echo "SMOKE TEST FAILED: $*" >&2; exit 1; }

# 1. "current" must exist and point at THIS build
[ -L "$DEPLOY_ROOT/current" ] || fail "$DEPLOY_ROOT/current is not a symlink"
target="$(readlink "$DEPLOY_ROOT/current")"
[ "$target" = "releases/$BUILD_NUMBER" ] \
    || fail "current points to '$target', expected 'releases/$BUILD_NUMBER'"
release="$DEPLOY_ROOT/releases/$BUILD_NUMBER"
py="$release/venv/bin/python"
[ -x "$py" ] || fail "no python in the release venv: $py"
echo "OK 1/5: current -> $target"

# 2. The deployed wheel must match the fingerprint written at build time
shopt -s nullglob
wheels=("$release"/*.whl)
shopt -u nullglob
[ "${#wheels[@]}" -eq 1 ] || fail "expected 1 wheel in $release, found ${#wheels[@]}"
wheel="${wheels[0]}"
[ -f "$release/BUILD_INFO.txt" ] || fail "BUILD_INFO.txt missing in $release"
want="$(grep '^sha256=' "$release/BUILD_INFO.txt" | cut -d= -f2)"
have="$(sha256sum "$wheel" | cut -d' ' -f1)"
[ -n "$want" ] || fail "no sha256 line in BUILD_INFO.txt"
[ "$want" = "$have" ] || fail "wheel sha256 differs from BUILD_INFO.txt"
echo "OK 2/5: wheel fingerprint matches BUILD_INFO.txt"

# Run everything from a scratch folder, so Python cannot import orqa from the
# workspace, and with a throwaway ORQA_HOME, so nothing real is touched.
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export ORQA_HOME="$tmp/orqa-home"
cd "$tmp"

# 3. orqa must be imported from INSIDE the release, not from source
where="$(timeout "$LIMIT" "$py" -c 'import orqa; print(orqa.__file__)')" \
    || fail "cannot import orqa with the release python"
case "$(realpath -m "$where")" in
    "$(realpath -m "$release")"/venv/*) ;;
    *) fail "orqa was imported from '$where', outside the release venv" ;;
esac
echo "OK 3/5: orqa is imported from the release venv"

# 4. --version must print the version that is in the wheel's name
version="$(basename "$wheel" | cut -d- -f2)"
out="$(timeout "$LIMIT" "$py" -m orqa --version)" || fail "orqa --version failed or timed out"
printf '%s\n' "$out" | grep -qF "$version" || fail "--version printed '$out', expected '$version'"
echo "OK 4/5: orqa --version -> $out"

# 5. A real command must start and exit 0
timeout "$LIMIT" "$py" -m orqa --help > /dev/null || fail "orqa --help failed or timed out"
echo "OK 5/5: orqa --help works"

echo "SMOKE TEST PASSED for build $BUILD_NUMBER"