#!/usr/bin/env bash
# Compatibility entry point. Update all appliance software through the same transaction.
set -euo pipefail
root="$(cd "$(dirname -- "$0")" && pwd)"
echo 'Display-only patching is retired; preserving your saved display preferences.'
exec bash "$root/update-dashboard.sh"
