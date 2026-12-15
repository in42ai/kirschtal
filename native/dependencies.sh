#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

checkout() {
    repo=$1
    version=$2
    commit=$3
    path=.tools/${repo##*/}
    if [ ! -d "$path" ]; then
        git clone --depth 1 --branch "$version" "https://github.com/$repo.git" "$path"
    fi
    if [ "$(git -C "$path" rev-parse HEAD)" != "$commit" ]; then
        echo "Expected $repo $version in $path" >&2
        exit 1
    fi
}

checkout godotengine/godot-cpp 10.0.0-stable 507ed9d840c01a3c5b2a39af8bb4000bfac30bf5
checkout bitcoin-core/secp256k1 v0.8.0 6e2c8bc4ecdc6e71dbe7a368f360d8d453ce435d
checkout LoupVaillant/Monocypher 4.0.3 ab2b16dd619ad5f6979a4fbe69cfa324a6fcc35f

# The 3.6 LTS series exposes the EC-JPAKE API. Use the official source release.
mbed=mbedtls-3.6.8
archive=".tools/$mbed.tar.bz2"
if [ ! -f "$archive" ]; then
    curl -fsSL --retry 3 --remove-on-error \
        "https://github.com/Mbed-TLS/mbedtls/releases/download/$mbed/$mbed.tar.bz2" -o "$archive"
fi
printf '%s  %s\n' bc54b818e87f49c0b3281dd85d24adaede0e63b4e822e3fbd49c005a38b9595b "$archive" | shasum -a 256 -c -
if [ ! -d ".tools/$mbed" ]; then
    tar -C .tools -xjf "$archive"
fi
ln -sfn "$mbed" .tools/mbedtls
