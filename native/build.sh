#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh native/dependencies.sh
cmake -S native -B .tools/native -DCMAKE_BUILD_TYPE=Release
cmake --build .tools/native --config Release --parallel 8
