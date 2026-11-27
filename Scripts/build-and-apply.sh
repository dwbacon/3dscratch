#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
APP_NAME="ScratchCodex"
BUILD_CONFIG="release"
OPEN_AFTER=1
BUILD_ONLY=0

usage() {
  cat <<USAGE
Usage: $0 [--no-open] [--build-only]

Builds, bundles, signs, installs, and optionally launches ScratchCodex.app.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-open)
      OPEN_AFTER=0
      shift
      ;;
    --build-only)
      BUILD_ONLY=1
      OPEN_AFTER=0
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

cd "$PROJECT_ROOT"

run_swift_build() {
  local log_file
  log_file="$(mktemp -t scratchcodex-swift-build.XXXXXX)"

  if swift build -c "$BUILD_CONFIG" 2>&1 | tee "$log_file"; then
    rm -f "$log_file"
    return 0
  fi

  if grep -Eq "compiled with module cache path|missing required module '?SwiftShims'?" "$log_file"; then
    echo "[build] SwiftPM cache points at an old checkout path; cleaning and retrying"
    rm -rf .build .swiftpm
    swift package clean >/dev/null 2>&1 || true
    rm -f "$log_file"
    swift build -c "$BUILD_CONFIG"
    return $?
  fi

  rm -f "$log_file"
  return 1
}

echo "[1/6] Building Swift executable"
run_swift_build

EXECUTABLE="$(swift build -c "$BUILD_CONFIG" --show-bin-path)/$APP_NAME"
if [[ ! -x "$EXECUTABLE" ]]; then
  echo "Missing executable: $EXECUTABLE" >&2
  exit 1
fi

STAGE_ROOT="/tmp/${APP_NAME}Build"
APP_DIR="$STAGE_ROOT/${APP_NAME}.app"
CONTENTS="$APP_DIR/Contents"
MACOS="$CONTENTS/MacOS"
RESOURCES="$CONTENTS/Resources"
ENGINE="$RESOURCES/Engine"

echo "[2/6] Staging app bundle outside project tree"
rm -rf "$STAGE_ROOT"
mkdir -p "$MACOS" "$RESOURCES" "$ENGINE"
cp "$EXECUTABLE" "$MACOS/$APP_NAME"
cp "$PROJECT_ROOT/Resources/Info.plist" "$CONTENTS/Info.plist"
cp -R "$PROJECT_ROOT/Resources/Web" "$RESOURCES/Web"

echo "[3/6] Copying compiler engine resources"
mkdir -p "$ENGINE"
cp -R "$PROJECT_ROOT/compiler" "$ENGINE/compiler"
cp -R "$PROJECT_ROOT/assets" "$ENGINE/assets"
cp -R "$PROJECT_ROOT/docs" "$ENGINE/docs"
mkdir -p "$ENGINE/tools"
cp "$PROJECT_ROOT/tools/scratchcodex_tool.py" "$ENGINE/tools/scratchcodex_tool.py"
cp "$PROJECT_ROOT/tools/scratchcodex_app_tool.py" "$ENGINE/tools/scratchcodex_app_tool.py"
cp "$PROJECT_ROOT/scratchpy.py" "$ENGINE/scratchpy.py"
for sample in fun_game.py snake_game.py cube_3d.py shape_editor_3d.py; do
  if [[ -f "$PROJECT_ROOT/$sample" ]]; then
    cp "$PROJECT_ROOT/$sample" "$ENGINE/$sample"
  fi
done

if [[ -f "$PROJECT_ROOT/vendor/turbowarp-scratch-gui/build/editor.html" ]]; then
  echo "[3/6] Bundling local TurboWarp editor"
  cp -R "$PROJECT_ROOT/vendor/turbowarp-scratch-gui/build" "$RESOURCES/TurboWarp"
else
  echo "[3/6] Local TurboWarp build missing; app will fall back to turbowarp.org/editor"
fi

echo "[4/6] Cleaning metadata and signing"
xattr -cr "$APP_DIR" || true
codesign --force --deep --sign - "$APP_DIR"

if [[ "$BUILD_ONLY" -eq 1 ]]; then
  echo "[OK] Build-only bundle staged at: $APP_DIR"
  exit 0
fi

echo "[5/6] Installing to /Applications"
pkill -x "$APP_NAME" 2>/dev/null || true
pkill -f "http.server .*${APP_NAME}\\.app/Contents/Resources/TurboWarp" 2>/dev/null || true
pkill -f "http.server .*Application Support/${APP_NAME}/EditorServerRoot" 2>/dev/null || true
sleep 0.5
rm -rf "/Applications/${APP_NAME}.app"
cp -R "$APP_DIR" "/Applications/${APP_NAME}.app"
xattr -cr "/Applications/${APP_NAME}.app" || true

echo "[6/6] Verifying installed app"
test -x "/Applications/${APP_NAME}.app/Contents/MacOS/$APP_NAME"
/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "/Applications/${APP_NAME}.app/Contents/Info.plist"

if [[ "$OPEN_AFTER" -eq 1 ]]; then
  open "/Applications/${APP_NAME}.app"
fi

echo "[OK] Installed /Applications/${APP_NAME}.app"
