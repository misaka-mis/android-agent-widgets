#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -z "$SDK" || ! -d "$SDK/platforms" ]]; then
  echo 'Set ANDROID_SDK_ROOT to an installed Android SDK with platforms/android-35 or newer.' >&2
  exit 2
fi
ANDROID_JAR="$(ls "$SDK"/platforms/android-*/android.jar 2>/dev/null | sort -V | tail -n 1)"
if [[ -z "$ANDROID_JAR" ]]; then
  echo 'Missing Android SDK platform android.jar' >&2
  exit 2
fi
for bin in javac aapt2 d8 apksigner keytool jar; do
  command -v "$bin" >/dev/null || { echo "Missing tool: $bin" >&2; exit 2; }
done
API="$(basename "$(dirname "$ANDROID_JAR")" | cut -d- -f2)"
if (( API < 35 )); then
  echo 'SDK platform 35+ required' >&2
  exit 2
fi

rm -rf build/classes build/compiled build/generated build/dex
mkdir -p build/classes build/compiled build/generated build/dex dist
aapt2 compile --dir res -o build/compiled/resources.zip
aapt2 link -o build/unsigned.apk --manifest AndroidManifest.xml \
  --java build/generated -I "$ANDROID_JAR" \
  --min-sdk-version 26 --target-sdk-version 35 build/compiled/resources.zip
javac -encoding UTF-8 -source 17 -target 17 -cp "$ANDROID_JAR" -d build/classes \
  $(find build/generated src -name '*.java' -type f)
d8 --lib "$ANDROID_JAR" --min-api 26 --output build/dex \
  $(find build/classes -name '*.class' -type f)
(cd build/dex && jar uf ../unsigned.apk classes.dex)

KEYSTORE="${KEYSTORE:-$PWD/build/debug.keystore}"
if [[ ! -f "$KEYSTORE" ]]; then
  keytool -genkeypair -keystore "$KEYSTORE" -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 3650 \
    -dname 'CN=Android Debug,O=Local Development,C=CN' >/dev/null
fi
apksigner sign --ks "$KEYSTORE" --ks-key-alias androiddebugkey \
  --ks-pass pass:android --key-pass pass:android \
  --out dist/continue-switch-debug.apk build/unsigned.apk
apksigner verify --verbose dist/continue-switch-debug.apk | head -n 8
printf 'Built: %s\n' "$PWD/dist/continue-switch-debug.apk"
