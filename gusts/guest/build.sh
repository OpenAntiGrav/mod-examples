#!/usr/bin/env bash
# Builds the module and copies it to ../ext/gusts.wasm.
# Needs `rustup target add wasm32-unknown-unknown`.
set -euo pipefail
cd "$(dirname "$0")"
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/gusts.wasm ../ext/gusts.wasm
ls -l ../ext/gusts.wasm
