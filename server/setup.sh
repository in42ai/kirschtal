#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .tools/net
zip=.tools/net/webrtc-native.zip
if [ ! -f "$zip" ]; then
    curl -fsSL --remove-on-error https://github.com/godotengine/webrtc-native/releases/download/1.2.2-stable/godot-extension-webrtc_native.zip -o "$zip"
fi
echo "98e9446921740d995bd9ca1be48798dc3c2ceed51e044a25ce18b3cff11f56e5  $zip" | shasum -a 256 -c -
unzip -oq "$zip" -d game
python3 -m venv .tools/net/venv
.tools/net/venv/bin/python -m pip install --disable-pip-version-check --only-binary=:all: -r server/requirements.txt
