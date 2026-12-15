# =============================================================================
# Builder Stage - Download assets at build time, build websockify, fetch noVNC
# MT5 installation is DEFERRED TO RUNTIME (in entrypoint) due to Wine 9.0 regression
# =============================================================================
FROM alpine:3.20 AS builder

RUN apk add --no-cache \
    git \
    curl \
    jq \
    go

# Download MT5 installer at BUILD TIME (fast, no Wine needed)
RUN mkdir -p /opt/mt5install && \
    curl -L -o /opt/mt5install/mt5setup.exe https://download.mql5.com/cdn/web/metaquotes.ltd/mt5/mt5setup.exe && \
    echo "MT5 installer downloaded: $(ls -lh /opt/mt5install/mt5setup.exe)"

# Build Go websockify from source at BUILD TIME
RUN git clone --depth 1 --branch v1.2.0 https://github.com/msquee/go-websockify /tmp/go-websockify && \
    cd /tmp/go-websockify && \
    CGO_ENABLED=0 go build -o /opt/websockify . && \
    rm -rf /tmp/go-websockify

# Clone noVNC at BUILD TIME
RUN git clone --depth 1 --branch v1.7.0 https://github.com/novnc/noVNC.git /opt/noVNC && \
    rm -rf /opt/noVNC/.git

# Download http-server for noVNC at BUILD TIME (optional, fallback to Python)
RUN curl -s "https://api.github.com/repos/TheWaWaR/simple-http-server/releases/latest" | \
    jq -r '.assets[]? | select((.name | contains("x86_64-unknown-linux-musl-simple")) and (.name | contains("sha") | not)) | .browser_download_url' | \
    xargs -r -I {} curl -L -o /opt/noVNC/http-server {} && \
    chmod +x /opt/noVNC/http-server 2>/dev/null || true

# Download mt5server.exe from GitHub releases at BUILD TIME (optional, create placeholder if missing)
RUN curl -s "https://api.github.com/repos/lucas-campagna/mt5linux/releases/latest" | \
    jq -r '.assets[]? | select(.name | contains("mt5server")) | .browser_download_url' | \
    xargs -r -I {} curl -L -o /opt/mt5server.exe {} && \
    echo "mt5server.exe downloaded: $(ls -lh /opt/mt5server.exe 2>/dev/null || echo 'NOT FOUND - creating placeholder')" && \
    [ -f /opt/mt5server.exe ] || echo "# Placeholder for mt5server.exe" > /opt/mt5server.exe

# Create opt tarball with websockify and noVNC for runtime stages
RUN tar czvf /opt.tar.gz /opt/websockify /opt/noVNC


# =============================================================================
# Base Runtime Stage - Common setup for all variants
# MT5 installation happens at CONTAINER STARTUP via entrypoint
# =============================================================================
FROM alpine:3.23 AS runtime-base

# Install only runtime dependencies (no build tools)
RUN apk add --no-cache \
    gnutls \
    wine \
    xvfb \
    x11vnc \
    xdotool \
    curl \
    ca-certificates \
    fluxbox \
    xterm \
    python3 \
    && rm -rf /var/cache/apk/*

WORKDIR /app

# Copy opt assets and MT5 installer/mt5server from builder
COPY --from=builder /opt.tar.gz /opt/mt5install/mt5setup.exe /opt/mt5server.exe /app

# Extract opt assets
RUN tar xzvf /app/opt.tar.gz -C / && \
    rm /app/opt.tar.gz

# Create wineprefix directory
RUN mkdir -p /opt/wineprefix/drive_c

# Copy mt5server.exe to wineprefix
RUN cp /app/mt5server.exe /opt/wineprefix/drive_c/mt5server.exe

# Copy automation scripts
COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

# Create MT5 runtime installation script (runs at container startup)
RUN cat > /usr/local/bin/install-mt5.sh << 'SCRIPT_EOF'
#!/bin/sh
set -eu

echo "============================================"
echo "MT5 Runtime Installer"
echo "============================================"
echo ""

MT5_EXE="/app/mt5setup.exe"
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

# Run MT5 installer
echo ""
echo "Running MT5 installer..."
echo "  Wine prefix: ${WINEPREFIX}"
echo "  Install path: ${MT5_PATH}"
echo ""

WINEDLLOVERRIDES="mscoree=" DISPLAY=:99 WINEPREFIX="${WINEPREFIX}" wine64 "${MT5_EXE}" /auto /path:"${MT5_PATH}" || true

# Wait for installation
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
SCRIPT_EOF
RUN chmod +x /usr/local/bin/install-mt5.sh

# Common environment
ENV NOVNC_PORT=5901
ENV NOVNC_HOST=0.0.0.0
ENV RPYC_PORT=18812
ENV WEBSOCKET_PORT=6080
ENV WINEPREFIX=/opt/wineprefix
ENV DISPLAY=:99

EXPOSE 5901 8080 18812 6080

# Default entrypoint: install MT5 if needed, then run main.sh
RUN cat > /usr/local/bin/entrypoint.sh << 'SCRIPT_EOF'
#!/bin/sh
set -eu

WINEPREFIX="/opt/wineprefix"

echo "============================================"
echo "MT5 Runtime Container"
echo "============================================"
echo ""

# Check if MT5 is already installed
if [ ! -f "${WINEPREFIX}/drive_c/MT5/terminal64.exe" ]; then
    echo "MT5 not found. Installing..."
    /usr/local/bin/install-mt5.sh
else
    echo "MT5 already installed at ${WINEPREFIX}/drive_c/MT5/terminal64.exe"
fi

echo ""
echo "Starting main.sh..."
exec /app/src/main.sh
SCRIPT_EOF
RUN chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]


# =============================================================================
# Default Runtime (full Alpine with all deps) - Target: runtime
# =============================================================================
FROM runtime-base AS runtime

# This is the default target, identical to runtime-base
# Kept for explicit targeting and backwards compatibility


# =============================================================================
# Slim Runtime - Minimal Alpine, stripped of docs/locale/unused libs
# =============================================================================
FROM runtime-base AS slim

# Remove unnecessary packages and clean up
RUN apk del --no-cache \
    curl \
    ca-certificates && \
    rm -rf /var/cache/apk/* /tmp/* /root/.cache && \
    # Strip MT5 of unnecessary files (will be re-created on first run)
    # Note: MT5 is installed at runtime, so these apply to future installs
    find /opt/wineprefix/drive_c/MT5 -name "*.chm" -delete 2>/dev/null || true && \
    find /opt/wineprefix/drive_c/MT5 -name "*.pdf" -delete 2>/dev/null || true && \
    find /opt/wineprefix/drive_c/MT5 -name "uninstall*" -delete 2>/dev/null || true && \
    # Remove Wine docs and locales we don't need
    rm -rf /usr/share/wine/gecko /usr/share/wine/mono /usr/share/doc /usr/share/man /usr/share/locale/*/LC_MESSAGES/wine* 2>/dev/null || true


# =============================================================================
# Distroless-style Runtime - Debian-slim base (better Wine/glibc compatibility)
# =============================================================================
FROM debian:12-slim AS distroless-base

# Install minimal runtime dependencies for Wine on Debian
RUN apt-get update && apt-get install -y --no-install-recommends \
    wine64 \
    xvfb \
    x11vnc \
    xdotool \
    curl \
    ca-certificates \
    gnupg2 \
    fluxbox \
    xterm \
    python3 \
    busybox \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy opt assets and MT5 installer/mt5server from builder
COPY --from=builder /opt.tar.gz /opt/mt5install/mt5setup.exe /opt/mt5server.exe /app

# Extract opt assets
RUN tar xzvf /app/opt.tar.gz -C / && \
    rm /app/opt.tar.gz

# Create wineprefix directory
RUN mkdir -p /opt/wineprefix/drive_c

# Copy mt5server.exe to wineprefix
RUN cp /app/mt5server.exe /opt/wineprefix/drive_c/mt5server.exe

# Copy automation scripts
COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

# Create MT5 runtime installation script (runs at container startup)
RUN cat > /usr/local/bin/install-mt5.sh << 'SCRIPT_EOF'
#!/bin/sh
set -eu

echo "============================================"
echo "MT5 Runtime Installer"
echo "============================================"
echo ""

MT5_EXE="/app/mt5setup.exe"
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

# Run MT5 installer
echo ""
echo "Running MT5 installer..."
echo "  Wine prefix: ${WINEPREFIX}"
echo "  Install path: ${MT5_PATH}"
echo ""

WINEDLLOVERRIDES="mscoree=" DISPLAY=:99 WINEPREFIX="${WINEPREFIX}" wine64 "${MT5_EXE}" /auto /path:"${MT5_PATH}" || true

# Wait for installation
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
SCRIPT_EOF
RUN chmod +x /usr/local/bin/install-mt5.sh

# Common environment
ENV NOVNC_PORT=5901
ENV NOVNC_HOST=0.0.0.0
ENV RPYC_PORT=18812
ENV WEBSOCKET_PORT=6080
ENV WINEPREFIX=/opt/wineprefix
ENV DISPLAY=:99

EXPOSE 5901 8080 18812 6080

# Default entrypoint: install MT5 if needed, then run main.sh
RUN cat > /usr/local/bin/entrypoint.sh << 'SCRIPT_EOF'
#!/bin/sh
set -eu

WINEPREFIX="/opt/wineprefix"

echo "============================================"
echo "MT5 Runtime Container"
echo "============================================"
echo ""

# Check if MT5 is already installed
if [ ! -f "${WINEPREFIX}/drive_c/MT5/terminal64.exe" ]; then
    echo "MT5 not found. Installing..."
    /usr/local/bin/install-mt5.sh
else
    echo "MT5 already installed at ${WINEPREFIX}/drive_c/MT5/terminal64.exe"
fi

echo ""
echo "Starting main.sh..."
exec /app/src/main.sh
SCRIPT_EOF
RUN chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]


# =============================================================================
# Distroless Target - Minimal Debian, cleanup only
# =============================================================================
FROM distroless-base AS distroless

# Cleanup
RUN apt-get clean && rm -rf /var/lib/apt/lists/* /var/cache/apt/* /usr/share/doc /usr/share/man /usr/share/locale

# Use busybox as minimal shell
RUN ln -sf /bin/busybox /bin/sh

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
