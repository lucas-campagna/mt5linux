"""Shared Docker operations for CLI and runtime."""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
from typing import Optional

MANAGED_LABEL = "mt5linux.managed=true"
SERVER_NAME_LABEL = "mt5linux.server-name"
SEARCH_ON_INIT_LABEL = "mt5linux.search-on-init"
MT5_LOGIN_LABEL = "mt5login"
MT5_PASSWORD_LABEL = "mt5password"
MT5_SERVER_LABEL = "mt5server"


def _run_docker(
    args: list[str], capture: bool = True, check: bool = False, silent: bool = False, text: bool = True, **kwargs
) -> subprocess.CompletedProcess:
    """Run a docker command."""
    cmd = ["docker"] + args
    if silent:
        return subprocess.run(cmd, capture_output=True, text=text, check=check, **kwargs)
    return subprocess.run(cmd, capture_output=capture, text=text, check=check, **kwargs)


def _is_docker_available() -> bool:
    """Check if Docker CLI is available."""
    import shutil
    return shutil.which("docker") is not None


def check_docker() -> None:
    """Check if Docker is available and usable."""
    if not _is_docker_available():
        sys.exit("Error: Docker CLI not found. Please install Docker.")
    try:
        result = subprocess.run(
            ["docker", "info"], capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            sys.exit(
                f"Error: Docker daemon is not accessible. "
                f"Details: {result.stderr.strip()}"
            )
    except OSError as e:
        sys.exit(f"Error: Failed to check Docker daemon: {e}")


def image_exists(image: str) -> bool:
    """Check if a Docker image exists locally."""
    result = _run_docker(["image", "inspect", image], capture=True, silent=True)
    return result.returncode == 0


def pull_image_if_missing(image: str, pull: bool = True) -> None:
    """Pull image only when missing locally and pull is requested."""
    if pull and not image_exists(image):
        result = _run_docker(["pull", image], capture=True, silent=True)
        if result.returncode != 0:
            sys.exit(f"Error: Failed to pull image '{image}': {result.stderr.strip()}")


def build_run_command(
    image: str,
    name: Optional[str] = None,
    rpyc_port: Optional[int] = None,
    novnc_port: Optional[int] = None,
    novnc_ws_port: Optional[int] = None,
    vnc_port: Optional[int] = None,
    mt5_login: Optional[str] = None,
    mt5_password: Optional[str] = None,
    mt5_server: Optional[str] = None,
    ui_password: Optional[str] = None,
    host: str = "0.0.0.0",
    restart: str = "unless-stopped",
    extra_env: Optional[dict[str, str]] = None,
    extra_labels: Optional[dict[str, str]] = None,
    extra_ports: Optional[dict[int, int]] = None,
) -> list[str]:
    """
    Build a docker run command with common mt5linux configuration.

    Args:
        image: Docker image to run
        name: Container name (None for Docker-generated)
        rpyc_port: Host port for RPyC (container 18812)
        novnc_port: Host port for noVNC HTTP page (container 8080)
        novnc_ws_port: Host port for noVNC WebSocket proxy (container 6080)
        vnc_port: Host port for VNC (container 5901)
        mt5_login: MT5 login for env var and label
        mt5_password: MT5 password for env var and label
        mt5_server: MT5 server for env var and label
        ui_password: noVNC password
        host: UI host for NOVNC_HOST env
        restart: Restart policy
        extra_env: Additional environment variables
        extra_labels: Additional labels
        extra_ports: Additional port mappings {host_port: container_port}

    Returns:
        List of command arguments for docker run
    """
    cmd = ["run", "-d", "--restart", restart]
    if name:
        cmd.extend(["--name", name])

    # RPyC port (container 18812)
    if rpyc_port:
        cmd.extend(["-p", f"{rpyc_port}:18812"])
    else:
        cmd.extend(["-p", "18812"])

    # noVNC HTTP page (container 8080)
    if novnc_port:
        cmd.extend(["-p", f"{novnc_port}:8080"])
    else:
        cmd.extend(["-p", "8080"])

    # noVNC WebSocket proxy (container 6080)
    if novnc_ws_port:
        cmd.extend(["-p", f"{novnc_ws_port}:6080"])
    else:
        cmd.extend(["-p", "6080"])

    # VNC port (container 5901)
    if vnc_port is not None:
        cmd.extend(["-p", f"{vnc_port}:5901"])
    else:
        cmd.extend(["-p", "5901"])

    # Extra ports
    if extra_ports:
        for host_port, container_port in extra_ports.items():
            cmd.extend(["-p", f"{host_port}:{container_port}"])

    # search_on_init is true when all credentials are provided
    search_on_init = bool(mt5_login and mt5_password and mt5_server)

    # Environment variables
    env_vars = [
        f"MT5_LOGIN={mt5_login or ''}",
        f"MT5_PASSWORD={mt5_password or ''}",
        f"MT5_SERVER={mt5_server or ''}",
        f"UI_PASSWORD={ui_password if ui_password is not None else ''}",
        f"UI_HOST={host}",
        "VNC_PORT=5901",
        "NOVNC_PORT=6080",  # Container WebSocket port
    ]
    if extra_env:
        for key, value in extra_env.items():
            env_vars.append(f"{key}={value}")

    for env in env_vars:
        cmd.extend(["-e", env])

    # Labels
    cmd.extend(["-l", MANAGED_LABEL])
    cmd.extend(["-l", f"{SEARCH_ON_INIT_LABEL}={str(search_on_init).lower()}"])
    if mt5_login:
        cmd.extend(["-l", f"{MT5_LOGIN_LABEL}={mt5_login}"])
    if mt5_password:
        cmd.extend(["-l", f"{MT5_PASSWORD_LABEL}={mt5_password}"])
    if mt5_server:
        cmd.extend(["-l", f"{MT5_SERVER_LABEL}={mt5_server}"])
    if extra_labels:
        for key, value in extra_labels.items():
            cmd.extend(["-l", f"{key}={value}"])

    cmd.append(image)
    return cmd


def get_published_port(name: str, container_port: int) -> int | None:
    """Return Docker's host port for a published container port."""
    result = _run_docker(
        [
            "inspect",
            "--format",
            "{{json .NetworkSettings.Ports}}",
            name,
        ],
        capture=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None

    try:
        bindings = json.loads(result.stdout).get(f"{container_port}/tcp")
        if bindings:
            return int(bindings[0]["HostPort"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None
    return None


def update_novnc_defaults(name: str, ws_host_port: int, ws_host: str) -> None:
    """Set noVNC's WebSocket endpoint to the externally published port."""
    defaults_json = json.dumps({"port": ws_host_port, "host": ws_host})
    command = (
        "attempt=0; "
        "ready=0; "
        'while [ "$attempt" -lt 100 ]; do '
        "if curl -fsS http://127.0.0.1:8080/defaults.json "
        ">/dev/null 2>&1; then ready=1; break; fi; "
        "attempt=$((attempt + 1)); sleep 0.1; done; "
        '[ "$ready" -eq 1 ] || exit 1; '
        f"printf '%s\\n' {shlex.quote(defaults_json)} "
        "> /opt/noVNC/defaults.json"
    )
    result = _run_docker(
        ["exec", name, "sh", "-c", command],
        capture=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Failed to set noVNC WebSocket port in container '{name}': "
            f"{result.stderr.strip()}"
        )


def inspect_container(name: str) -> dict | None:
    """Inspect a container and return parsed JSON."""
    result = _run_docker(
        ["inspect", name, "--format", "{{json .}}"],
        capture=True,
        silent=True,
    )
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        return None


def get_container_ports(container_info: dict) -> dict[str, int]:
    """Extract host ports from container inspect info."""
    ports_info = container_info.get("NetworkSettings", {}).get("Ports", {})
    host_ports = {}
    for container_port, bindings in ports_info.items():
        if bindings:
            host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])
    return host_ports


def get_container_labels(container_info: dict) -> dict[str, str]:
    """Extract labels from container inspect info."""
    return container_info.get("Config", {}).get("Labels", {})


def is_managed_container(container_info: dict) -> bool:
    """Check if container is managed by mt5linux."""
    labels = get_container_labels(container_info)
    return labels.get("mt5linux.managed") == "true"


def get_managed_containers(all_containers: bool = False) -> list[dict]:
    """Get all managed mt5linux containers."""
    ps_args = ["ps"]
    if all_containers:
        ps_args.append("-a")
    ps_args.extend(["--format", "{{.Names}}|{{.Ports}}|{{.Image}}|{{.Status}}"])

    result = _run_docker(ps_args, capture=True, text=True, check=False)
    if result.returncode != 0:
        return []

    containers = []
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|")
        if len(parts) < 4:
            continue
        name, ports, image, status = parts
        if not image.startswith("lprett/mt5linux:"):
            continue
        info = inspect_container(name)
        if info and is_managed_container(info):
            info["_name"] = name
            info["_ports_str"] = ports
            info["_status"] = status
            containers.append(info)
    return containers