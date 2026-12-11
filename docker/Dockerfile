# =============================================================================
# Builder Stage - Install MT5 in Wine, build websockify, fetch assets
# =============================================================================
FROM alpine:3.20 AS builder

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
    WINEDLLOVERRIDES="mscoree=" DISPLAY=:99 WINEPREFIX=/opt/wineprefix wine64 /tmp/mt5install/mt5setup.exe /auto /path:"C:/MT5" && \
    timeout=120; while ! [ -d "/opt/wineprefix/drive_c/MT5/terminal64.exe" ] && [ $timeout -gt 0 ]; do sleep 1; timeout=$((timeout - 1)); done; \
    kill $XVFB_PID 2>/dev/null || true

# Build Go websockify from source
RUN git clone --depth 1 --branch v1.2.0 https://github.com/msquee/go-websockify /tmp/go-websockify && \
    cd /tmp/go-websockify && \
    CGO_ENABLED=0 go build -o /opt/websockify .

# Clone noVNC
RUN git clone --depth 1 --branch v1.7.0 https://github.com/novnc/noVNC.git /opt/noVNC && \
    rm -rf /opt/noVNC/.git

# Download http-server from GitHub releases
RUN curl -s "https://api.github.com/repos/TheWaWaR/simple-http-server/releases/latest" | \
    jq -r '.assets[] | select((.name | contains("x86_64-unknown-linux-musl-simple")) and (.name | contains("sha") | not)) | .browser_download_url' | \
    xargs -I {} curl -L -o /opt/noVNC/http-server {}

# Download mt5server.exe from GitHub releases
RUN curl -s "https://api.github.com/repos/lucas-campagna/mt5linux/releases/latest" | \
    jq -r '.assets[] | select(.name | contains("mt5server")) | .browser_download_url' | \
    xargs -I {} curl -L -o /opt/wineprefix/drive_c/mt5server.exe {}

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
    ca-certificates

WORKDIR /app

# Copy MT5 installation and opt assets
COPY --from=builder /mt5.tar.gz /opt.tar.gz /opt/wineprefix/drive_c/mt5server.exe /app

# Extract MT5 and opt
RUN tar xzvf /mt5.tar.gz -C /opt/wineprefix/drive_c/MT5 && \
    tar xzvf /opt.tar.gz -C / && \
    rm /mt5.tar.gz /opt.tar.gz

# Copy automation scripts
COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

# Common environment
ENV NOVNC_PORT=5901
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
    # Strip MT5 of unnecessary files
    find /opt/wineprefix/drive_c/MT5 -name "*.chm" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "*.pdf" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "uninstall*" -delete && \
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
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy MT5 installation and opt assets from builder
COPY --from=builder /mt5.tar.gz /opt.tar.gz /opt/wineprefix/drive_c/mt5server.exe /app

# Extract MT5 and opt
RUN tar xzvf /mt5.tar.gz -C /opt/wineprefix/drive_c/MT5 && \
    tar xzvf /opt.tar.gz -C / && \
    rm /mt5.tar.gz /opt.tar.gz

# Copy automation scripts
COPY src/ /app/src/
RUN chmod +x /app/src/*.sh

# Common environment
ENV NOVNC_PORT=5901
ENV NOVNC_HOST=0.0.0.0
ENV RPYC_PORT=18812
ENV WEBSOCKET_PORT=6080

EXPOSE 5901 8080 18812 6080

ENTRYPOINT ["/app/src/main.sh"]


# =============================================================================
# Distroless Target - Minimal Debian, no package manager, no shell
# =============================================================================
FROM distroless-base AS distroless

# Remove package manager and shell, keep only essentials
RUN apt-get purge -y --auto-remove \
    apt \
    apt-utils \
    dpkg \
    bash \
    sh && \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/* /usr/share/doc /usr/share/man /usr/share/locale && \
    # Strip MT5
    find /opt/wineprefix/drive_c/MT5 -name "*.chm" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "*.pdf" -delete && \
    find /opt/wineprefix/drive_c/MT5 -name "uninstall*" -delete

# Use a minimal shell for entrypoint (busybox)
RUN apt-get update && apt-get install -y --no-install-recommends busybox && \
    ln -sf /bin/busybox /bin/sh && \
    apt-get purge -y --auto-remove apt apt-utils dpkg && \
    rm -rf /var/lib/apt/lists/*