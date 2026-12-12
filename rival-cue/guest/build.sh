#!/usr/bin/env bash
# Builds the module and copies it to ../ext/rival_cue.wasm.
# Needs `rustup target add wasm32-unknown-unknown`.
set -euo pipefail
cd "$(dirname "$0")"
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/rival_cue.wasm ../ext/rival_cue.wasm
ls -l ../ext/rival_cue.wasm
