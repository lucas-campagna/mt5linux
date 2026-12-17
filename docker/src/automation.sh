#!/bin/sh
set -e

XDOTOOL="xdotool"
export DISPLAY=:0

toggle_algo_trading() {
  WINDOW_ID=$($XDOTOOL search --onlyvisible --classname terminal64.exe 2>/dev/null | head -n 1)
  [ -n "$WINDOW_ID" ] || return 1
  $XDOTOOL windowfocus --sync "$WINDOW_ID"
  $XDOTOOL key --clearmodifiers ctrl+e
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
    WINDOW_ID=$($XDOTOOL search --classname terminal64.exe 2>/dev/null | head -n 1)
    [ -n "$WINDOW_ID" ] && break
    sleep 0.1
  done
  $XDOTOOL set_window $WINDOW_ID key Alt f a
}

wait_teminal64_open() {
  while true; do
    $XDOTOOL search --onlyvisible --classname "terminal64.exe" 2>/dev/null && return 0
    sleep 1
  done
}

get_search_server_window_id() {
  for WINDOW_ID in $($XDOTOOL search --onlyvisible --classname "terminal64.exe" 2>/dev/null); do
    WINDOW_NAME=$($XDOTOOL getwindowname $WINDOW_ID 2>/dev/null)
    [ -z "$WINDOW_NAME" ] || continue

    # Filter out 1x1 placeholder windows.
    GEOM=$($XDOTOOL getwindowgeometry $WINDOW_ID 2>/dev/null | grep -oE '[0-9]+x[0-9]+' | head -n1)
    [ -n "$GEOM" ] && [ "$GEOM" != "1x1" ] || continue

    printf '%s\n' "$WINDOW_ID"
    return 0
  done
  return 1
}

is_open_search_server_window() {
  get_search_server_window_id >/dev/null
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
  INPUT_X=62
  INPUT_Y=88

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

  SEARCH_WINDOW_ID=$(get_search_server_window_id) || return 1
  log_info "Focusing server search window $SEARCH_WINDOW_ID"
  $XDOTOOL windowraise "$SEARCH_WINDOW_ID" 2>/dev/null || true
  $XDOTOOL windowfocus --sync "$SEARCH_WINDOW_ID" || return 1

  log_info "Server search: typing $SERVER_NAME"
  $XDOTOOL mousemove --window "$SEARCH_WINDOW_ID" "$INPUT_X" "$INPUT_Y"
  $XDOTOOL click 1
  $XDOTOOL key ctrl+a
  $XDOTOOL type --clearmodifiers --delay 25 "$SERVER_NAME"
  $XDOTOOL key Enter
  sleep 3
  close_search_server_window
}

close_search_server_window() {
  CANCEL_BUTTON="800 635"
  $XDOTOOL mousemove $CANCEL_BUTTON click 1
}

update_manager_automation() {
  LATER_BUTTON="570 445"
  while true; do
    while true; do
      UPDATE_WINDOW=$($XDOTOOL search --onlyvisible --name "LiveUpdate" 2>/dev/null | head -n1)
      [ -n "$UPDATE_WINDOW" ] && break
      sleep 1
    done
    $XDOTOOL mousemove $LATER_BUTTON click 1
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
    $XDOTOOL key alt+f+l
  fi

  # Check if already logged in by looking for terminal window with account info
  if is_already_logged_in >/dev/null; then
    log_info "MT5 already logged in, skipping login automation"
    return 0
  fi

  while true; do
    LOGIN_WINDOW_ID=$($XDOTOOL search --onlyvisible --name "Login" 2>/dev/null | head -n1)
    [ -z "$LOGIN_WINDOW_ID" ] && sleep 2 && continue
    LOGIN_WINDOW_CLASSNAME=$($XDOTOOL getwindowclassname $LOGIN_WINDOW_ID)
    [ "$LOGIN_WINDOW_CLASSNAME" != "terminal64.exe" ] && sleep 1 && continue

    $XDOTOOL windowfocus --sync "$LOGIN_WINDOW_ID"
    if [ -n "$MT5_LOGIN" ] && [ -n "$MT5_PASSWORD" ] && [ -n "$MT5_SERVER" ]; then
      # 1. Overwrite Login
      $XDOTOOL key ctrl+a
      $XDOTOOL type --clearmodifiers "$MT5_LOGIN"
      $XDOTOOL key Tab
      # 2. Overwrite Password
      $XDOTOOL key ctrl+a
      $XDOTOOL type --clearmodifiers "$MT5_PASSWORD"
      $XDOTOOL key Tab Tab
      # 3. Overwrite Server
      $XDOTOOL key ctrl+a
      $XDOTOOL type --clearmodifiers "$MT5_SERVER"
      # 4. Press OK
      $XDOTOOL key Tab
      $XDOTOOL key Enter
    else
      # Press CANCEL
      $XDOTOOL key Tab Tab Tab Tab Tab Enter
    fi

    while [ -n "$($XDOTOOL search --onlyvisible --name "Login" 2>/dev/null | head -n1)" ]; do
      sleep 1
    done
  done
}

is_already_logged_in() {
  if [ -z "$MT5_LOGIN" ] || [ -z "$MT5_SERVER" ]; then
    return 1
  fi
  for WINDOW_ID in $($XDOTOOL search --classname "terminal64.exe" 2>/dev/null); do
    WINDOW_NAME=$($XDOTOOL getwindowname $WINDOW_ID 2>/dev/null)
    if [ -n "$WINDOW_NAME" ]; then
      # Check if window name contains both login and server (indicates already logged in)
      case "$WINDOW_NAME" in
        *"$MT5_LOGIN"*"$MT5_SERVER"*|*"$MT5_SERVER"*"$MT5_LOGIN"*)
          return 0
          ;;
      esac
    fi
  done
  return 1
}

init_wine() {
  log_info "Initializing Wine..."
  wineboot -init >&2 2>/dev/null || true
  while [ ! -d "$WIN_ROOT" ]; do sleep 0.5; done

  [ -e "$WIN_ROOT/server" ] || mkfifo -m 666 "$WIN_ROOT/server"
  mkdir -p "$WIN_ROOT/server_search_done"
  [ -e "$WIN_ROOT/algo_trading" ] || mkfifo -m 666 "$WIN_ROOT/algo_trading"
}
