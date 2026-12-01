#!/bin/sh
# Run Rewaita Qt directly from the source tree.
cd "$(dirname "$0")" || exit 1
exec python3 -m rewaita_qt "$@"
