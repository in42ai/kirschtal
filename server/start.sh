#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec .tools/net/venv/bin/python server/rooms.py
