#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -x ./target/release/painel ]; then
  exec ./target/release/painel "$@"
fi
if [ -x ./target/debug/painel ]; then
  exec ./target/debug/painel "$@"
fi
exec cargo run -- "$@"
