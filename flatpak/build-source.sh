#!/bin/sh
# Create the source archive consumed by the Flatpak manifest.
#
# The archive is placed inside flatpak/ so flatpak-builder can use it in
# sandboxed builds. Re-run this after changing the application source.
set -eu

cd "$(dirname "$0")/.."

tar \
  --sort=name \
  --mtime='UTC 2020-01-01' \
  --owner=0 \
  --group=0 \
  --numeric-owner \
  --exclude=./.git \
  --exclude=./.flatpak-builder \
  --exclude=./.venv \
  --exclude=./build \
  --exclude=./builddir \
  --exclude=./dist \
  --exclude=./repo \
  --exclude=./flatpak \
  --exclude='./*.egg-info' \
  --exclude='./*.flatpak' \
  --exclude='*/__pycache__' \
  --exclude='*.pyc' \
  -czf flatpak/rewaita-qt-source.tar.gz .

echo "Wrote flatpak/rewaita-qt-source.tar.gz"
