#!/usr/bin/env bash
set -euo pipefail

exec uvx --from 'git+https://github.com/brianbell-x/codehygiene@c14c3cd9b120af89f417ba24e91aae960806cedc' codehygiene --no-update-check "$@"
