#!/bin/sh
# Build Atrium (release): full bake/GPU tool + runtime-only binary.
# BLOOD_CPU=generic for the weak-hardware floor.
# Cold build compiles vendored bgpu (~178k lines): minutes, not
# seconds, hence 900 s. The runtime entry references no GLB
# parser, image decoder or GPU backend, so dead-stripping drops
# all three from atrium-runtime.
set -eu
cd "$(dirname "$0")"
if ! command -v blood >/dev/null 2>&1; then
    PATH="$HOME/workspace/blood-spike/toolchain/toolchains/v0.0.26:$PATH"
    export PATH
fi
out="${1:-./atrium}"
timeout 900 blood build --release -o "$out"
timeout 900 blood build --release atrium.runtime.main -o ./atrium-runtime
ls -l "$out" ./atrium-runtime
