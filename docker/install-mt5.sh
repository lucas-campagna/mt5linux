#!/bin/sh
set -eu

echo "============================================"
echo "MT5 Runtime Installer"
echo "============================================"
echo ""

MT5_EXE="/opt/mt5install/mt5setup.exe"
WINEPREFIX="/opt/wineprefix"
MT5_PATH="C:/MT5"

# Verify installer exists
if [ ! -f "${MT5_EXE}" ]; then
    echo "ERROR: MT5 installer not found at ${MT5_EXE}"
    exit 1
fi
echo "Using installer: ${MT5_EXE} ($(ls -lh ${MT5_EXE}))"

# Start Xvfb
echo "Starting Xvfb on :99..."
Xvfb :99 -screen 0 1024x768x16 >/dev/null 2>&1 &
XVFB_PID=$!
sleep 3

if ! kill -0 ${XVFB_PID} 2>/dev/null; then
    echo "ERROR: Xvfb failed to start"
    exit 1
fi
echo "Xvfb started (PID: ${XVFB_PID})"

# Run MT5 installer (ignore exit code - Wine often returns non-zero on success)
echo ""
echo "Running MT5 installer..."
echo "  Wine prefix: ${WINEPREFIX}"
echo "  Install path: ${MT5_PATH}"
echo ""

WINEDLLOVERRIDES="mscoree=" DISPLAY=:99 WINEPREFIX="${WINEPREFIX}" wine64 "${MT5_EXE}" /auto /path:"${MT5_PATH}" || true

# Wait for installation (up to 5 minutes)
echo ""
echo "Waiting for terminal64.exe to appear..."
timeout=300
while [ ! -f "${WINEPREFIX}/drive_c/MT5/terminal64.exe" ] && [ ${timeout} -gt 0 ]; do
    # Check if installer process is still running
    if ! pgrep -f "mt5setup.exe" >/dev/null 2>&1; then
        echo ""
        echo "Installer process ended, checking for terminal64.exe..."
        sleep 5
        break
    fi
    sleep 2
    timeout=$((timeout - 2))
    echo -n "."
done
echo ""

if [ -f "${WINEPREFIX}/drive_c/MT5/terminal64.exe" ]; then
    echo ""
    echo "============================================"
    echo "SUCCESS: MT5 installed!"
    echo "============================================"
    ls -la "${WINEPREFIX}/drive_c/MT5/terminal64.exe"
else
    echo ""
    echo "============================================"
    echo "FAILED: MT5 installation timed out"
    echo "============================================"
    find "${WINEPREFIX}" -name "*.exe" -o -name "MT5" 2>/dev/null | head -20
    exit 1
fi

# Kill Xvfb (VNC will start its own)
kill ${XVFB_PID} 2>/dev/null || true

echo ""
echo "Installation complete."
