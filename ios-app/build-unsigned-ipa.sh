#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v xcodegen >/dev/null 2>&1; then
  echo "error: xcodegen is required (brew install xcodegen)" >&2
  exit 1
fi
if ! command -v xcodebuild >/dev/null 2>&1; then
  echo "error: xcodebuild is required (run this on macOS with Xcode)" >&2
  exit 1
fi

rm -rf build VOIDAI.xcodeproj
xcodegen generate --spec project.yml

build_ipa() {
  local scheme="$1"
  local app_name="$2"
  local ipa_name="$3"

  xcodebuild \
    -project VOIDAI.xcodeproj \
    -scheme "$scheme" \
    -configuration Release \
    -sdk iphoneos \
    -destination 'generic/platform=iOS' \
    -derivedDataPath build \
    CODE_SIGNING_ALLOWED=NO \
    CODE_SIGNING_REQUIRED=NO \
    CODE_SIGN_IDENTITY="" \
    CODE_SIGN_ENTITLEMENTS="" \
    build

  local app="build/Build/Products/Release-iphoneos/${app_name}.app"
  if [ ! -d "$app" ]; then
    echo "error: build produced no app at $app" >&2
    exit 1
  fi

  rm -rf build/Payload
  mkdir -p build/Payload
  cp -R "$app" build/Payload/
  (
    cd build
    rm -f "$ipa_name"
    zip -qry "$ipa_name" Payload
  )
  echo "unsigned IPA: $(pwd)/build/${ipa_name}"
}

build_ipa VOIDAI VOIDAI VOIDAI-unsigned.ipa
build_ipa VOIDAIBOT VOIDAIBOT VOIDAI-BOT-unsigned.ipa
build_ipa VOIDAITERMINAL VOIDAITERMINAL VOIDAI-Terminal-unsigned.ipa
build_ipa VOIDAIBOTTERMINAL VOIDAIBOTTERMINAL VOIDAI-BOT-Terminal-unsigned.ipa
build_ipa VOIDASIGPT VOIDASIGPT VOIDASI-GPT-unsigned.ipa
