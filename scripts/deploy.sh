#!/usr/bin/env bash
# Deploy the wheel built by this Jenkins build into a NEW release directory,
# then switch "current" to it. Releases are never overwritten.
set -euo pipefail

DEPLOY_ROOT="${DEPLOY_ROOT:-/opt/cicd-demo/python}"
BUILD_NUMBER="${BUILD_NUMBER:?BUILD_NUMBER must be set (Jenkins sets it automatically)}"
KEEP_RELEASES="${KEEP_RELEASES:-5}"
ARTIFACT_DIR="${ARTIFACT_DIR:-artifacts}"
DRY_RUN="${DRY_RUN:-0}"   # 1 = only print what retention would delete

# 0. Refuse strange input before any path is built from it.
case "$BUILD_NUMBER" in
  ''|*[!0-9]*) echo "BUILD_NUMBER must be digits only, got: $BUILD_NUMBER" >&2; exit 1 ;;
esac
case "$KEEP_RELEASES" in
  ''|*[!0-9]*|0) echo "KEEP_RELEASES must be a positive whole number" >&2; exit 1 ;;
esac

# 1. Check that the files are exactly what the build stored.
( cd "$ARTIFACT_DIR" && sha256sum -c SHA256SUMS )

shopt -s nullglob
wheels=("$ARTIFACT_DIR"/*.whl)
if [ "${#wheels[@]}" -ne 1 ]; then
  echo "Expected exactly 1 wheel in $ARTIFACT_DIR/, found ${#wheels[@]}" >&2
  exit 1
fi
WHEEL="${wheels[0]}"

# 2. Only one deploy at a time on this machine.
mkdir -p "$DEPLOY_ROOT/releases"
exec 9>"$DEPLOY_ROOT/.deploy.lock"
flock -n 9 || { echo "Another deploy is already running" >&2; exit 1; }

RELEASE="$DEPLOY_ROOT/releases/$BUILD_NUMBER"
if [ -e "$RELEASE" ]; then
  echo "Release $BUILD_NUMBER already exists; releases are never overwritten" >&2
  exit 1
fi
echo "Deploying $WHEEL -> $RELEASE"

# 3. New release folder with its own virtualenv.
#    (Never move a venv after creation: its scripts contain absolute paths.)
mkdir -p "$RELEASE"
python3 -m venv "$RELEASE/venv"

# 4. Install the tested wheel with the same pinned versions CI used.
"$RELEASE/venv/bin/pip" install --quiet --disable-pip-version-check \
  -c constraints.txt "$WHEEL"

# 5. Prove the release starts BEFORE it goes live, then mark it complete.
"$RELEASE/venv/bin/orqa" --version
cp "$ARTIFACT_DIR/BUILD_INFO.txt" "$RELEASE/BUILD_INFO.txt"
touch "$RELEASE/.complete"   # written last: only finished releases have it

# 6. Atomically point "current" at the new release.
ln -sfn "$RELEASE" "$DEPLOY_ROOT/current.tmp"
mv -Tf "$DEPLOY_ROOT/current.tmp" "$DEPLOY_ROOT/current"

# 7. Retention: keep the newest KEEP_RELEASES finished releases, never delete
#    the one "current" points to, and clear out unfinished leftovers.
remove_release() {
  if [ "$DRY_RUN" = "1" ]; then
    echo "would delete: $1"
  else
    rm -rf -- "$1"
  fi
}

current_target="$(readlink -f "$DEPLOY_ROOT/current")"
kept=0
while read -r name; do
  [[ "$name" =~ ^[0-9]+$ ]] || continue          # never touch foreign folders
  dir="$DEPLOY_ROOT/releases/$name"
  if [ ! -e "$dir/.complete" ]; then
    remove_release "$dir"
  elif [ "$(readlink -f "$dir")" = "$current_target" ] || [ "$kept" -lt "$KEEP_RELEASES" ]; then
    kept=$((kept + 1))
  else
    remove_release "$dir"
  fi
done < <(find "$DEPLOY_ROOT/releases" -maxdepth 1 -mindepth 1 -printf '%f\n' | sort -rn)

echo "Deployed build $BUILD_NUMBER -> $DEPLOY_ROOT/current"