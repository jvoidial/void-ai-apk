#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/android-app"

./gradlew assembleDebug

APK_PATH="app/build/outputs/apk/debug/app-debug.apk"
if [ ! -f "$APK_PATH" ]; then
  echo "APK build failed or APK not found." >&2
  exit 1
fi

DEST_DIR="${1:-}"
if [ -z "$DEST_DIR" ] && [ -d /sdcard/Download ]; then
  DEST_DIR=/sdcard/Download
fi

if [ -n "$DEST_DIR" ]; then
  mkdir -p "$DEST_DIR"
  cp "$APK_PATH" "$DEST_DIR/VOID-AI-Odysseus.apk"
  echo "APK built and copied to: $DEST_DIR/VOID-AI-Odysseus.apk"
else
  echo "APK built: $PWD/$APK_PATH"
fi
