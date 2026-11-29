#!/usr/bin/env bash
# Exit on error
set -o errexit

echo "==> 1. Installing Python dependencies..."
pip install -r requirements.txt

echo "==> 2. Building frontend production assets..."
if command -v npm &> /dev/null; then
  (cd ../frontend && npm install && npm run build)
fi

echo "==> 3. Compiling C++ steganography engine (if g++ is available)..."
if command -v g++ &> /dev/null; then
  g++ -O3 -std=c++17 encoding/steganography.cpp -o encoding/steg || true
fi

echo "==> Build complete!"
