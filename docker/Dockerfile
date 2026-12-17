# =============================================================================
# Builder Stage - Install MT5 in Wine at BUILD TIME (Alpine 3.23 / Wine 10.19)
# =============================================================================
FROM alpine:3.23 AS builder

RUN apk add --no-cache \
    git \
    wine \
    xvfb \
    curl \
    jq \
    go

RUN mkdir -p /opt/wineprefix

# Download and install MetaTrader 5
RUN mkdir -p /tmp/mt5install && \
    curl -L -o /tmp/mt5install/mt5setup.exe https://download.mql5.com/cdn/web/metaquotes.ltd/mt5/mt5setup.exe && \
    Xvfb :99 -screen 0 1024x768x16 >/dev/null 2>&1 & \
    XVFB_PID=$! && \
    sleep 2 && \
    WINEDLLOVERRIDES="mscoree=" DISPLAY=:99 WINEPREFIX=/opt/wineprefix wine64 /tmp/mt5install/mt5setup.exe /auto /path:"C:/MT5" || true && \
    timeout=300; while ! [ -f "/opt/wineprefix/drive_c/MT5/terminal64.exe" ] && [ $timeout -gt 0 ]; do \
        if ! pgrep -f "mt5setup.exe" >/dev/null 2>&1; then \
            echo "Installer process ended, checking for terminal64.exe..."; \
            sleep 5; \
            break; \
        fi; \
        sleep 1; \
        timeout=$((timeout - 1)); \
    done; \
    kill $XVFB_PID 2>/dev/null || true

# Verify MT5 was installed
RUN [ -f "/opt/wineprefix/drive_c/MT5/terminal64.exe" ] || (echo "ERROR: MT5 installation failed" && exit 1)

# Build Go websockify from source
RUN git clone --depth 1 --branch v1.2.0 https://github.com/msquee/go-websockify /tmp/go-websockify && \
    cd /tmp/go-websockify && \
    CGO_ENABLED=0 go build -o /opt/websockify . && \
    rm -rf /tmp/go-websockify

# Clone noVNC
RUN git clone --depth 1 --branch v1.7.0 https://github.com/novnc/noVNC.git /opt/noVNC && \
    rm -rf /opt/noVNC/.git

# Download http-server from GitHub releases (optional, fallback to Python)
RUN curl -s "https://api.github.com/repos/TheWaWaR/simple-http-server/releases/latest" | \
    jq -r '.assets[]? | select((.name | contains("x86_64-unknown-linux-musl-simple")) and (.name | contains("sha") | not)) | .browser_download_url' | \
    xargs -r -I {} curl -L -o /opt/noVNC/http-server {} && \
    chmod +x /opt/noVNC/http-server 2>/dev/null || true

# Download mt5server.exe from GitHub releases (optional, create placeholder if missing)
RUN curl -s "https://api.github.com/repos/lucas-campagna/mt5linux/releases/latest" | \
    jq -r '.assets[]? | select(.name | contains("mt5server")) | .browser_download_url' | \
    xargs -r -I {} curl -L -o /opt/wineprefix/drive_c/mt5server.exe {} && \
    echo "mt5server.exe: $(ls -lh /opt/wineprefix/drive_c/mt5server.exe 2>/dev/null || echo 'NOT FOUND - creating placeholder')" && \
    [ -f /opt/wineprefix/drive_c/mt5server.exe ] && xxd /opt/wineprefix/drive_c/mt5server.exe | head -1 | grep -q "4d5a" || (echo "Invalid mt5server.exe, creating placeholder" && echo "# Placeholder for mt5server.exe" > /opt/wineprefix/drive_c/mt5server.exe)

# Prepare MT5 and opt tarballs for runtime stages
RUN cd /opt/wineprefix/drive_c/MT5 && \
    rm -rf uninstall.exe Profiles/Default/* Bases/Default && \
    tar czvf /mt5.tar.gz * && \
    tar czvf /opt.tar.gz /opt/websockify /opt/noVNC


# =============================================================================
# Base Runtime Stage - Common setup for all variants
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
    py3-rpyc \
    py3-pip \
    && rm -rf /var/cache/apk/*

# Note: MetaTrader5 Python package is Windows-only, not installable on Linux
# RPyC server (mt5server.exe) runs in Wine and is downloaded from GitHub releases

WORKDIR /app

# Copy MT5 installation and opt assets from builder
COPY --from=builder /mt5.tar.gz /opt.tar.gz /opt/wineprefix/drive_c/mt5server.exe /app

# Create wineprefix directory
RUN mkdir -p /opt/wineprefix/drive_c/MT5

# Extract MT5 and opt
RUN tar xzvf /app/mt5.tar.gz -C /opt/wineprefix/drive_c/MT5 && \
    tar xzvf /app/opt.tar.gz -C / && \
    rm /app/mt5.tar.gz /app/opt.tar.gz

# Copy automation scripts
COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

# Common environment
ENV NOVNC_HOST=0.0.0.0
ENV RPYC_PORT=18812
ENV WEBSOCKET_PORT=6080

EXPOSE 5901 8080 18812 6080

ENTRYPOINT ["/app/src/main.sh"]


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
    find /opt/wineprefix/drive_c/MT5 -name "*.chm" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "*.pdf" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "uninstall*" -delete && \
    rm -rf /usr/share/wine/gecko /usr/share/wine/mono /usr/share/doc /usr/share/man /usr/share/locale/*/LC_MESSAGES/wine* 2>/dev/null || true


# =============================================================================
# Distroless-style Runtime - Debian-slim base
# =============================================================================
FROM debian:12-slim AS distroless-base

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

COPY --from=builder /mt5.tar.gz /opt.tar.gz /opt/wineprefix/drive_c/mt5server.exe /app

# Create wineprefix directory
RUN mkdir -p /opt/wineprefix/drive_c/MT5

# Extract MT5 and opt
RUN tar xzvf /app/mt5.tar.gz -C /opt/wineprefix/drive_c/MT5 && \
    tar xzvf /app/opt.tar.gz -C / && \
    rm /app/mt5.tar.gz /app/opt.tar.gz

COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

ENV NOVNC_HOST=0.0.0.0
ENV RPYC_PORT=18812
ENV WEBSOCKET_PORT=6080

EXPOSE 5901 8080 18812 6080

ENTRYPOINT ["/app/src/main.sh"]


# =============================================================================
# Distroless Target - Minimal Debian, cleanup only
# =============================================================================
FROM distroless-base AS distroless

RUN apt-get clean && rm -rf /var/lib/apt/lists/* /var/cache/apt/* /usr/share/doc /usr/share/man /usr/share/locale
RUN ln -sf /bin/busybox /bin/sh

ENTRYPOINT ["/app/src/main.sh"]
