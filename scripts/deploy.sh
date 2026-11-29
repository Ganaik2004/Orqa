#!/usr/bin/env bash
# deploy.sh - install the archived wheel as a new versioned release,
# verify it, then switch "current" to it in one atomic step.
set -euo pipefail

: "${DEPLOY_ROOT:?DEPLOY_ROOT is required}"
: "${BUILD_NUMBER:?BUILD_NUMBER is required}"
ARTIFACT_DIR="${ARTIFACT_DIR:-artifacts}"
CONSTRAINTS="${CONSTRAINTS:-constraints.txt}"
KEEP="${KEEP:-5}"

if ! [[ "$BUILD_NUMBER" =~ ^[0-9]+$ ]]; then
    echo "ERROR: BUILD_NUMBER must be digits only, got '$BUILD_NUMBER'" >&2
    exit 1
fi
if [ ! -f "$CONSTRAINTS" ]; then
    echo "ERROR: constraints file not found: $CONSTRAINTS" >&2
    exit 1
fi

# 1. Exactly one wheel
shopt -s nullglob
wheels=("$ARTIFACT_DIR"/*.whl)
shopt -u nullglob
if [ "${#wheels[@]}" -ne 1 ]; then
    echo "ERROR: expected exactly 1 wheel in $ARTIFACT_DIR, found ${#wheels[@]}" >&2
    exit 1
fi
wheel="${wheels[0]}"

releases="$DEPLOY_ROOT/releases"
release="$releases/$BUILD_NUMBER"
mkdir -p "$releases"

if [ -e "$release" ]; then
    echo "ERROR: release $BUILD_NUMBER already exists; refusing to overwrite it" >&2
    exit 1
fi

# 2. Build the new release NEXT TO the live one. If anything fails,
#    the half-built folder is deleted and "current" is never touched.
ok=0
cleanup() {
    if [ "$ok" -ne 1 ]; then
        echo "Deploy failed: removing incomplete release $BUILD_NUMBER" >&2
        rm -rf "$release"
    fi
}
trap cleanup EXIT

mkdir "$release"
python3 -m venv "$release/venv"
"$release/venv/bin/pip" install -c "$CONSTRAINTS" "$wheel"
"$release/venv/bin/python" -m orqa --version
cp "$wheel" "$release/"
if [ -f "$ARTIFACT_DIR/BUILD_INFO.txt" ]; then
    cp "$ARTIFACT_DIR/BUILD_INFO.txt" "$release/"
fi

# 3. Atomic switch: make a new link, then rename it over "current".
#    rename() is one indivisible step, so users see the old or the new release, never nothing.
rm -f "$DEPLOY_ROOT/.current.new"
ln -sfn "releases/$BUILD_NUMBER" "$DEPLOY_ROOT/.current.new"
mv -Tf "$DEPLOY_ROOT/.current.new" "$DEPLOY_ROOT/current"
ok=1
echo "Deployed build $BUILD_NUMBER -> $DEPLOY_ROOT/current"

# 4. Retention: keep the newest KEEP releases (numeric order), never the live one.
live="$(readlink "$DEPLOY_ROOT/current")"
mapfile -t all < <(find "$releases" -mindepth 1 -maxdepth 1 -type d -name '[0-9]*' -printf '%f\n' | sort -n)
total="${#all[@]}"
if [ "$total" -gt "$KEEP" ]; then
    for name in "${all[@]:0:$((total - KEEP))}"; do
        if [ "releases/$name" = "$live" ]; then
            continue
        fi
        echo "Removing old release $name"
        rm -rf "$releases/$name"
    done
fi