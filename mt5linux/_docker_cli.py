"""Docker CLI implementation for mt5linux."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

from mt5linux._docker_ops import (
    MANAGED_LABEL,
    SERVER_NAME_LABEL,
    SEARCH_ON_INIT_LABEL,
    MT5_LOGIN_LABEL,
    MT5_PASSWORD_LABEL,
    MT5_SERVER_LABEL,
    check_docker as _check_docker,
    image_exists,
    pull_image_if_missing,
    build_run_command,
    get_published_port,
    update_novnc_defaults,
    inspect_container,
    get_container_ports,
    get_container_labels,
    is_managed_container,
    get_managed_containers,
    _run_docker,
)


class DockerCLI:
    """Linux Docker CLI for managing MetaTrader 5 containers."""

    def __init__(self, check_docker: bool = True):
        if check_docker:
            _check_docker()

    def managed_container_names(self, all_containers: bool = False) -> list[str]:
        """Return managed container names."""
        return [
            container["_name"]
            for container in get_managed_containers(all_containers=all_containers)
        ]

    def _run_docker(
        self, args: list[str], capture: bool = True, check: bool = False, silent: bool = False
    ) -> subprocess.CompletedProcess:
        """Wrapper for shared _run_docker for backward compatibility with tests."""
        import subprocess
        cmd = ["docker"] + args
        if silent:
            return subprocess.run(cmd, capture_output=True, text=True, check=check)
        return subprocess.run(cmd, capture_output=capture, text=True, check=check)

    def _get_managed_containers(self, all_containers: bool = False) -> list[dict]:
        """Wrapper for shared get_managed_containers for backward compatibility with tests."""
        containers = get_managed_containers(all_containers=all_containers)
        # Convert to old format expected by tests
        result = []
        for c in containers:
            ports = get_container_ports(c)
            ports_str = ", ".join(f"0.0.0.0:{p}->{cp}/tcp" for cp, p in ports.items())
            result.append({
                "name": c["_name"],
                "status": c["_status"],
                "ports": ports_str,
                "image": c.get("Config", {}).get("Image", "unknown"),
                "labels": ",".join(f"{k}={v}" for k, v in get_container_labels(c).items()),
            })
        return result

    def _check_docker(self) -> None:
        """Wrapper for shared check_docker for backward compatibility with tests."""
        _check_docker()

    def _is_managed(self, name: str) -> bool:
        """Check if a container is managed by mt5linux."""
        info = self._inspect_container(name)
        if not info:
            return False
        return is_managed_container(info)

    def _inspect_container(self, name: str) -> dict | None:
        """Get detailed container info via docker inspect."""
        return inspect_container(name)

    def _get_endpoints(self, container: dict) -> dict:
        """Extract endpoint information from container."""
        ports = get_container_ports(container)
        return {
            "rpyc": ports.get("18812"),
            "novnc": ports.get("8080"),  # HTTP page port
            "novnc_ws": ports.get("6080"),  # WebSocket proxy port
            "vnc": ports.get("5901"),
        }

    def run(
        self,
        name: str | None,
        tag: str,
        rpyc_port: int | None,
        novnc_port: int | None,
        novnc_ws_port: int | None,
        vnc_port: int | None,
        mt5_login: str | None,
        mt5_password: str | None,
        mt5_server: str | None,
        ui_password: str | None,
        host: str,
        pull: bool,
    ) -> int:
        """Create and start a managed MT5 container."""
        image = f"lprett/mt5linux:{tag}"

        # Check for duplicate name
        if name is not None:
            existing = self._run_docker(["ps", "-a", "--format", "{{.Names}}", "--filter", f"name=^{name}$"])
            names = [n for n in existing.stdout.strip().split("\n") if n]
            if name in names:
                sys.exit(f"Error: Container '{name}' already exists.")

        # Pull image only when missing locally
        pull_image_if_missing(image, pull)

        # Build docker run command using shared logic
        cmd = build_run_command(
            image=image,
            name=name,
            rpyc_port=rpyc_port,
            novnc_port=novnc_port,
            novnc_ws_port=novnc_ws_port,
            vnc_port=vnc_port,
            mt5_login=mt5_login,
            mt5_password=mt5_password,
            mt5_server=mt5_server,
            ui_password=ui_password,
            host=host,
        )

        print("Creating container...")
        result = self._run_docker(cmd, capture=True, silent=True)
        if result.returncode != 0:
            sys.exit(f"Error: Failed to create container: {result.stderr.strip()}")

        container_id = result.stdout.strip()
        # Resolve actual container name (Docker-generated when --name not provided)
        inspect_name = name or container_id
        import time
        time.sleep(2)

        container_info = self._inspect_container(inspect_name)
        if not container_info:
            sys.exit("Error: Container created but cannot inspect.")
        actual_name = container_info.get("Name", "").lstrip("/") or inspect_name

        # Update noVNC defaults.json with actual host WebSocket port
        ws_host_port = get_published_port(actual_name, 6080)
        if ws_host_port:
            update_novnc_defaults(actual_name, ws_host_port, host)

        # Print endpoints
        ports = get_container_ports(container_info)
        print(f"Container '{actual_name}' created successfully.")
        print(f"  RPyC endpoint: localhost:{ports.get('18812', 'unknown')}")
        print(f"  noVNC endpoint: http://localhost:{ports.get('8080', 'unknown')}")
        print(f"  noVNC WebSocket: localhost:{ports.get('6080', 'unknown')}")
        print(f"  VNC endpoint: localhost:{ports.get('5901', 'unknown')}")
        print("  Restart policy: unless-stopped")
        return 0

    def compose_up(self, file_path: str, pull: bool) -> int:
        """Create and start servers from YAML composition."""
        path = Path(file_path)
        if not path.is_file():
            sys.exit(f"Error: Composition file '{file_path}' not found.")

        # Read .env for interpolation
        env_values = {}
        env_path = Path.cwd() / ".env"
        if env_path.is_file():
            from dotenv import dotenv_values
            env_values = dotenv_values(dotenv_path=env_path, interpolate=False)

        _check_yaml_available()
        with open(path) as f:
            try:
                config = yaml.safe_load(f)
            except yaml.YAMLError as e:
                sys.exit(f"Error: Invalid YAML: {e}")

        if not config or "servers" not in config:
            sys.exit("Error: Invalid composition file. Missing 'servers:' section.")

        servers = config["servers"]
        if not isinstance(servers, dict):
            sys.exit("Error: 'servers' must be a mapping of server names to parameters.")

        for server_name, params in servers.items():
            if not isinstance(params, dict):
                sys.exit(f"Error: Server '{server_name}' must have a parameter mapping.")

            print(f"Creating server '{server_name}'...")

            # Resolve parameters with precedence:
            # 1. Explicit CLI/YAML values
            # 2. .env values
            # 3. Generated/defaults
            resolved = self._resolve_compose_params(params, env_values, server_name)

            # Pull image if needed (only lprett/mt5linux allowed; tag selectable)
            image = resolved.get("image")
            if image:
                prefix = "lprett/mt5linux:"
                if not isinstance(image, str) or not image.startswith(prefix):
                    sys.exit(f"Error: Only lprett/mt5linux images are allowed for server '{server_name}'. Use 'tag' instead.")
                tag = image[len(prefix):]
            else:
                tag = str(resolved.get("tag", "latest"))
            image = f"lprett/mt5linux:{tag}"
            pull_image_if_missing(image, pull)

            # Build and run container using shared logic
            host = resolved.get("host", resolved.get("ui_host", "0.0.0.0"))
            mt5_login = resolved.get("mt5_login", "")
            mt5_password = resolved.get("mt5_password", "")
            mt5_server = resolved.get("mt5_server", "")
            ui_password = resolved.get("ui_password")

            cmd = build_run_command(
                image=image,
                name=server_name,
                rpyc_port=resolved.get("rpyc_port"),
                novnc_port=resolved.get("novnc_port"),
                novnc_ws_port=resolved.get("novnc_ws_port"),
                vnc_port=resolved.get("vnc_port"),
                mt5_login=mt5_login,
                mt5_password=mt5_password,
                mt5_server=mt5_server,
                ui_password=ui_password,
                host=host,
                extra_labels={SERVER_NAME_LABEL: server_name},
            )

            result = self._run_docker(cmd, capture=True, silent=True)
            if result.returncode != 0:
                sys.exit(f"Error: Failed to create container for server '{server_name}': {result.stderr.strip()}")

            # Update noVNC defaults.json with actual host WebSocket port
            import time
            time.sleep(2)
            ws_host_port = get_published_port(server_name, 6080)
            if ws_host_port:
                update_novnc_defaults(server_name, ws_host_port, resolved.get('host', resolved.get('ui_host', '0.0.0.0')))

            print(f"  Server '{server_name}' created.")

        print("All servers created successfully.")
        return 0

    def _resolve_compose_params(
        self, params: dict, env_values: dict, server_name: str
    ) -> dict:
        """Interpolate .env references and apply YAML values or defaults."""
        params = self._interpolate_env_references(params, env_values, server_name)

        # Default values matching MetaTrader5.__init__
        defaults = {
            "tag": "latest",
            "rpyc_port": None,  # auto-assign
            "novnc_port": None,  # auto-assign (HTTP page, container 8080)
            "novnc_ws_port": None,  # auto-assign (WebSocket proxy, container 6080)
            "vnc_port": None,  # auto-assign
            "mt5_login": None,
            "mt5_password": None,
            "mt5_server": None,
            "ui_password": None,
            "host": "0.0.0.0",
            "ui_host": "0.0.0.0",
        }

        resolved = {}
        for key, default in defaults.items():
            # .env values are used only through explicit ${VARIABLE} references.
            # Literal YAML values otherwise override defaults.
            if key in params and params[key] is not None:
                resolved[key] = params[key]
            else:
                resolved[key] = default

        return resolved

    def _interpolate_env_references(
        self, value: object, env_values: dict, server_name: str
    ) -> object:
        """Substitute ${VARIABLE} references in YAML values from the .env file."""
        if isinstance(value, str):
            def replace(match: re.Match) -> str:
                variable = match.group(1)
                env_value = env_values.get(variable)
                if env_value is None:
                    sys.exit(
                        f"Error: .env variable '{variable}' referenced by server "
                        f"'{server_name}' is not defined."
                    )
                return str(env_value)

            return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", replace, value)

        if isinstance(value, dict):
            return {
                key: self._interpolate_env_references(item, env_values, server_name)
                for key, item in value.items()
            }

        if isinstance(value, list):
            return [
                self._interpolate_env_references(item, env_values, server_name)
                for item in value
            ]

        return value

    def compose_down(self, file_path: str) -> int:
        """Stop and remove servers from YAML composition."""
        path = Path(file_path)
        if not path.is_file():
            sys.exit(f"Error: Composition file '{file_path}' not found.")

        _check_yaml_available()
        with open(path) as f:
            config = yaml.safe_load(f)

        if not config or "servers" not in config:
            sys.exit("Error: Invalid composition file. Missing 'servers:' section.")

        servers = config["servers"]
        for server_name in servers:
            print(f"Removing server '{server_name}'...")
            self.stop(server_name)
            self.rm(server_name)
            print(f"  Server '{server_name}' removed.")

        return 0

    def list_containers(self, all: bool = False) -> int:
        """List managed MT5 containers."""
        containers = get_managed_containers(all_containers=all)

        if not containers:
            print("No managed MT5 containers found.")
            return 0

        print(f"{'NAME':<20} {'STATUS':<15} {'RPyC':<8} {'noVNC':<8} {'VNC':<8}")
        print("-" * 65)
        for c in containers:
            endpoints = self._get_endpoints(c)
            rpyc = str(endpoints["rpyc"]) if endpoints["rpyc"] else "-"
            novnc = str(endpoints["novnc"]) if endpoints["novnc"] else "-"
            vnc = str(endpoints["vnc"]) if endpoints["vnc"] else "-"
            status = c["_status"].split(" ")[0]
            print(f"{c['_name']:<20} {status:<15} {rpyc:<8} {novnc:<8} {vnc:<8}")
        return 0

    def inspect(self, name: str) -> int:
        """Inspect a managed MT5 container."""
        info = self._inspect_container(name)
        if not info:
            sys.exit(f"Error: Container '{name}' not found.")

        labels = get_container_labels(info)
        if not is_managed_container(info):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")

        ports = get_container_ports(info)

        print(f"Name: {name}")
        print(f"Status: {info.get('State', {}).get('Status', 'unknown')}")
        print(f"Image: {info.get('Config', {}).get('Image', 'unknown')}")
        print(f"Restart Policy: {info.get('HostConfig', {}).get('RestartPolicy', {}).get('Name', 'unknown')}")
        print(f"Created: {info.get('Created', 'unknown')}")
        print()
        print("Endpoints:")
        print(f"  RPyC: localhost:{ports.get('18812', 'not mapped')}")
        print(f"  noVNC: http://localhost:{ports.get('8080', 'not mapped')}")
        print(f"  noVNC WebSocket: localhost:{ports.get('6080', 'not mapped')}")
        print(f"  VNC: localhost:{ports.get('5901', 'not mapped')}")
        print()
        print("Labels:")
        for k, v in labels.items():
            if k.startswith("mt5linux."):
                print(f"  {k}: {v}")
        return 0

    def start(self, name: str) -> int:
        """Start a stopped managed container."""
        if not self._is_managed(name):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")
        result = self._run_docker(["start", name], capture=True, silent=True)
        if result.returncode == 0:
            print(f"Container '{name}' started.")
        return result.returncode

    def stop(self, name: str) -> int:
        """Stop a running managed container."""
        if not self._is_managed(name):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")
        result = self._run_docker(["stop", name], capture=True, silent=True)
        if result.returncode == 0:
            print(f"Container '{name}' stopped.")
        return result.returncode

    def restart(self, name: str) -> int:
        """Restart a managed container."""
        if not self._is_managed(name):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")
        result = self._run_docker(["restart", name], capture=True, silent=True)
        if result.returncode == 0:
            print(f"Container '{name}' restarted.")
        return result.returncode

    def logs(self, name: str, follow: bool = False, tail: int = 100) -> int:
        """Show logs from a managed container."""
        if not self._is_managed(name):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")
        args = ["logs", "--tail", str(tail)]
        if follow:
            args.append("-f")
        args.append(name)
        result = self._run_docker(args, capture=False)
        return result.returncode

    def rm(self, name: str) -> int:
        """Remove a managed container."""
        if not self._is_managed(name):
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")
        # Stop first if running
        self._run_docker(["stop", name], capture=True, silent=True)
        result = self._run_docker(["rm", name], capture=True, silent=True)
        if result.returncode == 0:
            print(f"Container '{name}' removed.")
        return result.returncode

    def _is_managed(self, name: str) -> bool:
        """Check if a container is managed by mt5linux."""
        result = self._run_docker([
            "inspect", name,
            "--format", "{{json .Config.Labels}}"
        ])
        if result.returncode != 0:
            return False
        import json
        try:
            labels = json.loads(result.stdout.strip())
            return labels.get("mt5linux.managed") == "true"
        except json.JSONDecodeError:
            return False


def _check_yaml_available() -> None:
    """Check if PyYAML is available."""
    if yaml is None:
        sys.exit(
            "Error: PyYAML is required for YAML commands. "
            "Install with: pip install 'mt5linux[linux]'"
        )