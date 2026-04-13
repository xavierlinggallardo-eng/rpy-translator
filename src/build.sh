#!/bin/bash
# Build script for RPY Translator

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Building executable..."
pyinstaller build.spec --clean

echo "Build complete! Executable is in dist/"
ls -la dist/
