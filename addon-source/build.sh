#!/bin/sh
# Builds vice-wraps-extras.asi. Needs Zig (or: pip install ziglang) and the VISE headers from Vice Wraps' source/libraries/vise.
set -e
cd "$(dirname "$0")"
if command -v zig >/dev/null; then ZIG=zig; else ZIG="python3 -m ziglang"; fi
$ZIG c++ -target x86_64-windows-gnu -std=c++20 -O2 -s -Wall -I "${VISE_HEADERS:-../../source/libraries/vise}" -shared vice-wraps-extras.cpp -o vice-wraps-extras.asi -lwinhttp -lbcrypt -lgdiplus -lole32 -lshell32 -luser32 -luuid
