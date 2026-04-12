#!/bin/bash
# AEGIS - Run from source (Linux)
# Uses all CPU cores for native module compilation

cd "$(dirname "$0")"

# Ensure unprivileged user namespaces for Electron sandbox
sudo sysctl -w kernel.unprivileged_userns_clone=1 2>/dev/null

# Install deps if node_modules missing
if [ ! -d "node_modules" ]; then
    echo "[AEGIS] Installing Node.js dependencies..."
    npm install --build-from-source -j$(nproc)
fi

# Check Python deps
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "[AEGIS] Installing Python dependencies..."
    pip install -r python/requirements.txt
fi

# Launch Electron with no-sandbox flag
echo "[AEGIS] Launching AEGIS Intelligence Platform..."
npx electron . --no-sandbox "$@"
