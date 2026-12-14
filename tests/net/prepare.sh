#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
work="$PWD/.tools/net"
godot="$PWD/.tools/Godot.app/Contents/MacOS/Godot"
export HOME="$work/home"
mkdir -p "$HOME" "$work/project/net" "$work/project/addons"
cp tests/net/project.godot tests/net/probe.gd tests/net/probe.tscn "$work/project/"
cp game/net/room.gd "$work/project/net/"
cp -R game/addons/webrtc_native "$work/project/addons/"
"$godot" --headless --path "$work/project" --import
if [ "${1:-}" = "--linux" ]; then
    mkdir -p "$work/linux" "$work/tls"
    unzip -oq .tools/templates.tpz 'templates/linux_*.arm64' -d .tools
    sed -e "s|../../templates/|$PWD/.tools/templates/|" tests/net/linux.cfg > "$work/project/export_presets.cfg"
    "$godot" --headless --path "$work/project" --export-release Linux "$work/linux/net.arm64"
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -noenc -days 1 \
        -subj /CN=rooms.test -addext "subjectAltName=DNS:rooms.test" \
        -keyout "$work/tls/key.pem" -out "$work/linux/rooms.crt"
    printf '[network]\ntls/certificate_bundle_override="/probe/rooms.crt"\n' > "$work/linux/override.cfg"
    "$work/venv/bin/python" -m pip install --disable-pip-version-check --target "$work/linux-packages" \
        --upgrade --platform any --only-binary=:all: --implementation py --python-version 3.15 --abi none -r server/requirements.txt
elif [ "${1:-}" = "--export" ]; then
    sed -e "s|../.tools/templates/|$PWD/.tools/templates/|" -e '/custom_template\/release/{p;s|custom_template/release|custom_template/debug|;}' -e 's/de.kirschtal.knoedel/de.kirschtal.probe/' game/export_presets.cfg > "$work/project/export_presets.cfg"
    "$godot" --headless --path "$work/project" --export-release macOS "$work/KirschtalNet.app"
fi
