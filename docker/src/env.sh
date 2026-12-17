#!/bin/sh
set -e

export WINEDEBUG=-all,+err
export DISPLAY=:0
export WINEARCH=win64
export VNC_PORT=5901
export NOVNC_PORT=6080
export NOVNC_PAGE_PORT=8080
export NOVNC_WS_HOST_PORT=${NOVNC_WS_HOST_PORT:-$NOVNC_PORT}
export WINEPREFIX=/opt/wineprefix
export WIN_ROOT="$WINEPREFIX/drive_c"
export MT5="$WIN_ROOT/MT5"
export WINEDLLOVERRIDES="mscoree="
export MT5_HOST=0.0.0.0

# Ensure wine64 is in PATH
export PATH="/usr/bin:$PATH"
