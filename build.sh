#!/bin/sh
# Build Atrium (release): full bake/GPU tool + runtime-only binary.
# BLOOD_CPU=generic for the weak-hardware floor.
# Cold build compiles vendored bgpu (~178k lines): minutes, not
# seconds, hence 900 s. The runtime entry references no GLB
# parser, image decoder or GPU backend, so dead-stripping drops
# all three from atrium-runtime.
set -eu
cd "$(dirname "$0")"
# Pin the shared Blood cache (see AGENTS.md): without this, shells
# with different XDG_CACHE_HOME silently split the cache. The
# per-checkout store inside it still makes a fresh copy build cold
# once (~130 s at BLOOD_JOBS=2); same-copy rebuilds are ~1 s.
BLOOD_CACHE_DIR="${BLOOD_CACHE_DIR:-$HOME/.cache/blood}"
export BLOOD_CACHE_DIR
if ! command -v blood >/dev/null 2>&1; then
    PATH="$HOME/workspace/blood-spike/toolchain/toolchains/v0.0.26:$PATH"
    export PATH
fi
out="${1:-./atrium}"
timeout 900 blood build --release -o "$out"
timeout 900 blood build --release atrium.runtime.main -o ./atrium-runtime
ls -l "$out" ./atrium-runtime
