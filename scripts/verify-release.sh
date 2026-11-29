#!/usr/bin/env bash
# Run on a workstation with a recent GitHub CLI; no installation or source upload.
set -euo pipefail
[[ $# == 1 && -f "$1" ]] || { echo 'Usage: bash scripts/verify-release.sh qft8-pibridge.tar.gz' >&2; exit 1; }
gh attestation verify "$1" --repo jamesvcc/qFT8PiBridge --signer-workflow jamesvcc/qFT8PiBridge/.github/workflows/release.yml --deny-self-hosted-runners
