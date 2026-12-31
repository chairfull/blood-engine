#!/bin/sh
# Build Atrium (release). BLOOD_CPU=generic for the weak-hardware floor.
set -eu
cd "$(dirname "$0")"
if ! command -v blood >/dev/null 2>&1; then
    PATH="$HOME/workspace/blood-spike/toolchain/toolchains/v0.0.26:$PATH"
    export PATH
fi
out="${1:-./atrium}"
timeout 300 blood build --release -o "$out"
ls -l "$out"
