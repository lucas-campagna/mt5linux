#!/bin/sh
set -e

toggle_algo_trading() {
  WINDOW_ID=$(xdotool search --onlyvisible --classname terminal64.exe 2>/dev/null | head -n 1)
  [ -n "$WINDOW_ID" ] || return 1
  xdotool windowfocus --sync "$WINDOW_ID"
  xdotool key --clearmodifiers ctrl+e
}

algo_trading_automation() {
  log_info "Starting Algo Trading hotkey automation"
  while true; do
    TOGGLE_COMMAND=$(cat "$WIN_ROOT/algo_trading")
    [ "$TOGGLE_COMMAND" = "toggle" ] || continue
    if ! toggle_algo_trading; then
      log_error "Could not send Ctrl+E to the MT5 terminal window"
    fi
  done
}

open_search_server_window() {
  while true; do
    WINDOW_ID=$(xdotool search --classname terminal64.exe 2>/dev/null | head -n 1)
    [ -n "$WINDOW_ID" ] && break
    sleep 0.1
  done
  xdotool set_window $WINDOW_ID key Alt f a
}

wait_teminal64_open() {
  while true; do
    xdotool search --onlyvisible --classname "terminal64.exe" 2>/dev/null && return 0
    sleep 1
  done
}

is_open_search_server_window() {
  for WINDOW_ID in $(xdotool search --classname "terminal64.exe" 2>/dev/null); do
    WINDOW_NAME=$(xdotool getwindowname $WINDOW_ID 2>/dev/null)
    if [ "$WINDOW_NAME" = "" ]; then
      # Filter out 1x1 placeholder windows
      GEOM=$(xdotool getwindowgeometry $WINDOW_ID 2>/dev/null | grep -oE '[0-9]+x[0-9]+' | head -n1)
      if [ -n "$GEOM" ] && [ "$GEOM" != "1x1" ]; then
        return 0
      fi
    fi
  done
  return 1
}

server_search_automation() {
  # FILE_TOP_MENU_BUTTON="21 41"
  # OPEN_AN_ACCOUNT_BUTTON_FILE_FLOAT_MENU="82 321"

  SEARCHED_SERVERS=""
  wait_teminal64_open

  log_info "Starting server search loop"
  while true; do
    if [ -p $WIN_ROOT/server ]; then
      TAB=$(printf '\t')
      REQUEST_ID=""
      SERVER_NAME=""
      IFS="$TAB" read -r REQUEST_ID SERVER_NAME < "$WIN_ROOT/server"
      if [ -z "$SERVER_NAME" ]; then
        # Accept the legacy request format, which contained only the server.
        SERVER_NAME=$REQUEST_ID
        REQUEST_ID=""
      fi
      [ -z "$SERVER_NAME" ] && continue
      RESULT_FILE=""
      if [ -n "$REQUEST_ID" ]; then
        RESULT_FILE="$WIN_ROOT/server_search_done/$REQUEST_ID"
      fi

      if [[ "$SEARCHED_SERVERS" == *"$SERVER_NAME"* ]]; then
        if [ -n "$RESULT_FILE" ]; then
          printf 'ok' > "$RESULT_FILE"
        fi
        continue
      fi

      log_info "Searching for server $SERVER_NAME..."
      if search_server_window "$SERVER_NAME"; then
        SEARCHED_SERVERS="${SEARCHED_SERVERS}${SERVER_NAME} "
        if [ -n "$RESULT_FILE" ]; then
          printf 'ok' > "$RESULT_FILE"
        fi
      else
        log_error "Server search failed for $SERVER_NAME"
        if [ -n "$RESULT_FILE" ]; then
          printf 'error' > "$RESULT_FILE"
        fi
      fi
    fi
  done
  log_error "Should never reach!!!"
}

search_server_window() {
  INPUT_ELEMENT="230 230"

  SERVER_NAME=$1
  [ -z "$SERVER_NAME" ] && return 1
  if ! is_open_search_server_window >/dev/null; then
    open_search_server_window
    local timeout=30
    local start_time=$(date +%s)
    while ! is_open_search_server_window >/dev/null; do
      if [ $(($(date +%s) - start_time)) -ge $timeout ]; then
        log_info "Timeout waiting for search server window, retrying..."
        open_search_server_window
        start_time=$(date +%s)
      fi
      sleep 0.1
    done
  fi
  log_info "Server search: typing $SERVER_NAME"
  xdotool mousemove $INPUT_ELEMENT click 1 type "$SERVER_NAME"
  xdotool key Enter
  sleep 3
  close_search_server_window
}

close_search_server_window() {
  CANCEL_BUTTON="800 635"
  xdotool mousemove $CANCEL_BUTTON click 1
}

update_manager_automation() {
  LATER_BUTTON="570 445"
  while true; do
    while true; do
      UPDATE_WINDOW=$(xdotool search --onlyvisible --name "LiveUpdate" 2>/dev/null | head -n1)
      [ -n "$UPDATE_WINDOW" ] && break
      sleep 1
    done
    xdotool mousemove $LATER_BUTTON click 1
    sleep 300
  done
}

login_automation() {
  if [ -n "$MT5_LOGIN" ] && [ -n "$MT5_PASSWORD" ] && [ -n "$MT5_SERVER" ]; then
    wait_teminal64_open
    sleep 3
    while is_open_search_server_window >/dev/null; do
      sleep 1
    done
    xdotool key alt+f+l
  fi

  while true; do
    LOGIN_WINDOW_ID=$(xdotool search --onlyvisible --name "Login" 2>/dev/null | head -n1)
    [ -z "$LOGIN_WINDOW_ID" ] && sleep 2 && continue
    LOGIN_WINDOW_CLASSNAME=$(xdotool getwindowclassname $LOGIN_WINDOW_ID)
    [ "$LOGIN_WINDOW_CLASSNAME" != "terminal64.exe" ] && sleep 1 && continue

    xdotool windowfocus --sync "$LOGIN_WINDOW_ID"
    if [ -n "$MT5_LOGIN" ] && [ -n "$MT5_PASSWORD" ] && [ -n "$MT5_SERVER" ]; then
      # 1. Overwrite Login
      xdotool key ctrl+a
      xdotool type --clearmodifiers "$MT5_LOGIN"
      xdotool key Tab
      # 2. Overwrite Password
      xdotool key ctrl+a
      xdotool type --clearmodifiers "$MT5_PASSWORD"
      xdotool key Tab Tab
      # 3. Overwrite Server
      xdotool key ctrl+a
      xdotool type --clearmodifiers "$MT5_SERVER"
      # 4. Press OK
      xdotool key Tab
      xdotool key Enter
    else
      # Press CANCEL
      xdotool key Tab Tab Tab Tab Tab Enter
    fi

    while [ -n "$(xdotool search --onlyvisible --name "Login" 2>/dev/null | head -n1)" ]; do
      sleep 1
    done
  done
}

init_wine() {
  log_info "Initializing Wine..."
  wineboot -init >&2 2>/dev/null || true
  while [ ! -d "$WIN_ROOT" ]; do sleep 0.5; done

  [ -e "$WIN_ROOT/server" ] || mkfifo -m 666 "$WIN_ROOT/server"
  mkdir -p "$WIN_ROOT/server_search_done"
  [ -e "$WIN_ROOT/algo_trading" ] || mkfifo -m 666 "$WIN_ROOT/algo_trading"
}
