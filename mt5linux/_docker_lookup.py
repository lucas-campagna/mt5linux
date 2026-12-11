"""Docker metadata lookup for server-name resolution."""

from __future__ import annotations

import json
import subprocess

MANAGED_LABEL = "mt5linux.managed=true"
SERVER_NAME_LABEL = "mt5linux.server-name"
SEARCH_ON_INIT_LABEL = "mt5linux.search-on-init"
MT5_LOGIN_LABEL = "mt5login"
MT5_PASSWORD_LABEL = "mt5password"
MT5_SERVER_LABEL = "mt5server"


def _run_docker(args: list[str], capture: bool = True) -> subprocess.CompletedProcess:
    """Run a docker command."""
    cmd = ["docker"] + args
    return subprocess.run(cmd, capture_output=capture, text=True, check=False)


def _is_docker_available() -> bool:
    """Check if Docker CLI is available."""
    import shutil
    return shutil.which("docker") is not None


def resolve_server_name(server_name: str) -> dict | None:
    """
    Resolve a server name to connection parameters via Docker metadata.

    Returns a dict with 'host', 'port', 'search_on_init' if found, None otherwise.
    """
    if not _is_docker_available():
        return None

    # Check if container exists and is managed
    result = _run_docker([
        "inspect", server_name,
        "--format", "{{json .}}"
    ])
    if result.returncode != 0:
        return None

    try:
        info = json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        return None

    # Verify it's a managed mt5linux container
    labels = info.get("Config", {}).get("Labels", {})
    if labels.get("mt5linux.managed") != "true":
        return None

    # Get the actual published RPyC port
    ports_info = info.get("NetworkSettings", {}).get("Ports", {})
    rpyc_port = None
    for container_port, bindings in ports_info.items():
        if container_port.startswith("18812/") and bindings:
            rpyc_port = int(bindings[0]["HostPort"])
            break

    if rpyc_port is None:
        return None

    # Get search_on_init from label
    search_on_init_str = labels.get("mt5linux.search-on-init", "true")
    search_on_init = search_on_init_str.lower() == "true"

    # Get MT5 credentials from labels
    mt5_login = labels.get("mt5login")
    mt5_password = labels.get("mt5password")
    mt5_server = labels.get("mt5server")

    return {
        "host": "localhost",
        "port": rpyc_port,
        "search_on_init": search_on_init,
        "mt5_login": mt5_login,
        "mt5_password": mt5_password,
        "mt5_server": mt5_server,
    }


def is_managed_container(name: str) -> bool:
    """Check if a container is managed by mt5linux."""
    if not _is_docker_available():
        return False
    result = _run_docker([
        "inspect", name,
        "--format", "{{json .Config.Labels}}"
    ])
    if result.returncode != 0:
        return False
    try:
        labels = json.loads(result.stdout.strip())
        return labels.get("mt5linux.managed") == "true"
    except json.JSONDecodeError:
        return False