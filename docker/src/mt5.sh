#!/bin/sh
set -e

. /app/src/automation.sh

start_rpyc_server() {
  log_info "Starting RPyC server on ${MT5_HOST}:${RPYC_PORT}..."
  
  # Use Windows mt5server.exe (runs in Wine) - required for MT5 access
  if [ -f /app/mt5server.exe ]; then
    # Check if it's a real executable (not placeholder) - use xxd to check PE header (MZ = 4d5a)
    if xxd /app/mt5server.exe 2>/dev/null | head -1 | grep -q "4d5a"; then
      wine64 /app/mt5server.exe --host "$MT5_HOST" --port "$RPYC_PORT" &
      RPYC_PID=$!
      log_info "Windows RPyC server started (PID: $RPYC_PID)"
    else
      log_warn "mt5server.exe is a placeholder - skipping RPyC server"
      log_warn "Please build mt5server.exe and add to GitHub releases for full functionality"
      RPYC_PID=0
      return 0
    fi
  else
    log_warn "mt5server.exe not found - skipping RPyC server"
    RPYC_PID=0
    return 0
  fi
}

start_mt5() {
  wine64 C:/MT5/terminal64.exe /portable &
  MT5_PID=$!
  wait_for_terminal64
}

start_watchdog() {
  watchdog_rpyc() {
    while true; do
      sleep 10
      if [ "$RPYC_PID" -gt 0 ] && ! kill -0 $RPYC_PID 2>/dev/null; then
        log_info "RPyC server crashed (PID: $RPYC_PID). Restarting..."
        start_rpyc_server
      fi
    done
  }
  watchdog_rpyc &
  WATCHDOG_PID=$!
}

wait_for_terminal64() {
  while ! xdotool search --classname 'terminal64.exe' 2>/dev/null; do
    sleep 1
  done
}

wait_for_mt5_and_type_server() {
  test $FIRST_RUN || return
  if [ "$MT5_SERVER" ]; then
    log_info "Waiting for MT5 start to search for server $MT5_SERVER"
    wait_for_terminal64
    search_server_window "$MT5_SERVER"
  fi
}
