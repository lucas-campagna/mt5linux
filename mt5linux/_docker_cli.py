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

from mt5linux._docker_runtime import _is_docker_available

MANAGED_LABEL = "mt5linux.managed=true"
SERVER_NAME_LABEL = "mt5linux.server-name"
SEARCH_ON_INIT_LABEL = "mt5linux.search-on-init"
MT5_LOGIN_LABEL = "mt5login"
MT5_PASSWORD_LABEL = "mt5password"
MT5_SERVER_LABEL = "mt5server"


class DockerCLI:
    """Linux Docker CLI for managing MetaTrader 5 containers."""

    def __init__(self, check_docker: bool = True):
        if check_docker:
            self._check_docker()

    def _check_docker(self) -> None:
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

    def _run_docker(
        self, args: list[str], capture: bool = True, check: bool = False, silent: bool = False
    ) -> subprocess.CompletedProcess:
        """Run a docker command."""
        cmd = ["docker"] + args
        if silent:
            # Suppress terminal output but keep captured stdout/stderr for callers.
            return subprocess.run(cmd, capture_output=True, text=True, check=check)
        return subprocess.run(cmd, capture_output=capture, text=True, check=check)

    def _image_exists(self, image: str) -> bool:
        """Check if a Docker image exists locally."""
        result = self._run_docker(["image", "inspect", image], capture=True, silent=True)
        return result.returncode == 0

    def managed_container_names(self, all_containers: bool = False) -> list[str]:
        """Return managed container names."""
        return [
            container["name"]
            for container in self._get_managed_containers(
                all_containers=all_containers
            )
        ]

    def _get_managed_containers(self, all_containers: bool = False) -> list[dict]:
        """Get all managed MT5 containers."""
        ps_args = ["ps", "--format", "{{.Names}}|{{.Status}}|{{.Ports}}|{{.Image}}|{{.Labels}}"]
        if all_containers:
            ps_args.insert(1, "-a")

        result = self._run_docker(ps_args)
        if result.returncode != 0:
            return []

        containers = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 5:
                continue
            name, status, ports, image, labels = parts
            if not image.startswith("lprett/mt5linux:"):
                continue
            if MANAGED_LABEL not in labels:
                continue
            containers.append({
                "name": name,
                "status": status,
                "ports": ports,
                "image": image,
                "labels": labels,
            })
        return containers

    def _inspect_container(self, name: str) -> dict | None:
        """Get detailed container info via docker inspect."""
        result = self._run_docker([
            "inspect", name,
            "--format", "{{json .}}"
        ])
        if result.returncode != 0:
            return None
        import json
        try:
            return json.loads(result.stdout.strip())
        except json.JSONDecodeError:
            return None

    def _get_label(self, labels: str, key: str) -> str | None:
        """Extract a label value from the labels string."""
        for label in labels.split(","):
            if label.startswith(key + "="):
                return label[len(key) + 1:]
        return None

    def _parse_ports(self, ports_str: str) -> dict[str, int]:
        """Parse Docker ports string into host port mappings."""
        mappings = {}
        # Format: "0.0.0.0:32768->18812/tcp, 0.0.0.0:32769->5901/tcp"
        for part in ports_str.split(","):
            part = part.strip()
            if "->" not in part:
                continue
            host_part, container_part = part.split("->")
            container_port = container_part.split("/")[0]
            host_match = re.search(r":(\d+)$", host_part)
            if host_match:
                host_port = int(host_match.group(1))
                mappings[container_port] = host_port
        return mappings

    def _get_endpoints(self, container: dict) -> dict:
        """Extract endpoint information from container."""
        ports = self._parse_ports(container["ports"])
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
        if pull and not self._image_exists(image):
            result = self._run_docker(["pull", image], capture=True, silent=True)
            if result.returncode != 0:
                sys.exit(f"Error: Failed to pull image '{image}': {result.stderr.strip()}")

        # Build docker run command
        cmd = ["run", "-d", "--restart", "unless-stopped"]
        if name:
            cmd.extend(["--name", name])

        # Port mappings
        if rpyc_port:
            cmd.extend(["-p", f"{rpyc_port}:18812"])
        else:
            cmd.extend(["-p", "18812"])

        # noVNC HTTP page (container 8080) - primary user-facing port
        if novnc_port:
            cmd.extend(["-p", f"{novnc_port}:8080"])
        else:
            cmd.extend(["-p", "8080"])

        # noVNC WebSocket proxy (container 6080) - for browser WebSocket connection
        if novnc_ws_port:
            cmd.extend(["-p", f"{novnc_ws_port}:6080"])
        else:
            cmd.extend(["-p", "6080"])

        # VNC port (container 5901) - expose on host for direct VNC access
        # Auto-assign host port unless explicitly specified
        if vnc_port is not None:
            cmd.extend(["-p", f"{vnc_port}:5901"])
        else:
            cmd.extend(["-p", "5901"])

        # search_on_init is always true when all credentials are provided
        search_on_init = bool(mt5_login and mt5_password and mt5_server)

        # Environment variables
        env_vars = [
            f"MT5_LOGIN={mt5_login or ''}",
            f"MT5_PASSWORD={mt5_password or ''}",
            f"MT5_SERVER={mt5_server or ''}",
            f"UI_PASSWORD={ui_password or ''}",
            f"UI_HOST={host}",
            "VNC_PORT=5901",
            "NOVNC_PORT=6080",  # Container WebSocket port
        ]
        for env in env_vars:
            cmd.extend(["-e", env])

        # Labels (server-name label is added after container creation when name is known)
        cmd.extend(["-l", MANAGED_LABEL])
        cmd.extend(["-l", f"{SEARCH_ON_INIT_LABEL}={str(search_on_init).lower()}"])
        if mt5_login:
            cmd.extend(["-l", f"{MT5_LOGIN_LABEL}={mt5_login}"])
        if mt5_password:
            cmd.extend(["-l", f"{MT5_PASSWORD_LABEL}={mt5_password}"])
        if mt5_server:
            cmd.extend(["-l", f"{MT5_SERVER_LABEL}={mt5_server}"])

        cmd.append(image)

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

        # Re-parse ports from inspect format
        ports_info = container_info.get("NetworkSettings", {}).get("Ports", {})
        host_ports = {}
        for container_port, bindings in ports_info.items():
            if bindings:
                host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])


        # Update noVNC defaults.json with actual host WebSocket port so browser can connect
        ws_host_port = host_ports.get("6080")
        if ws_host_port:
            self._update_novnc_defaults(actual_name, ws_host_port, host)

        print(f"Container '{actual_name}' created successfully.")
        print(f"  RPyC endpoint: localhost:{host_ports.get('18812', 'unknown')}")
        print(f"  noVNC endpoint: http://localhost:{host_ports.get('8080', 'unknown')}")
        print(f"  noVNC WebSocket: localhost:{host_ports.get('6080', 'unknown')}")
        print(f"  VNC endpoint: localhost:{host_ports.get('5901', 'unknown')}")
        print("  Restart policy: unless-stopped")
        return 0

    def _update_novnc_defaults(self, name: str, ws_host_port: int, ws_host: str) -> None:
        """Update noVNC defaults.json with actual host WebSocket port."""
        # The noVNC page reads defaults.json to know where to connect for WebSocket
        # We need to update it with the actual host port since it may differ from container port
        # Start a background process in the container that periodically updates the file
        # to overcome the startup script overwriting it.
        defaults_json = f'{{"port": {ws_host_port}, "host": "{ws_host}"}}'
        escaped_json = defaults_json.replace('"', '\\"')
        # Run a background loop that updates the file every 2 seconds
        bg_cmd = f'while true; do echo "{escaped_json}" > /opt/noVNC/defaults.json; sleep 2; done &'
        cmd = ["exec", "-d", name, "sh", "-c", bg_cmd]
        result = self._run_docker(cmd, capture=True)
        if result.returncode != 0:
            print(f"Warning: Failed to start noVNC defaults.json updater: {result.stderr.strip()}")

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
            if pull and not self._image_exists(image):
                result = self._run_docker(["pull", image], capture=True, silent=True)
                if result.returncode != 0:
                    sys.exit(f"Error: Failed to pull image '{image}' for server '{server_name}': {result.stderr.strip()}")

            # Build and run container
            cmd = ["run", "-d", "--restart", "unless-stopped", "--name", server_name]

            # Ports
            rpyc_port = resolved.get("rpyc_port")
            novnc_port = resolved.get("novnc_port")      # HTTP page (container 8080)
            novnc_ws_port = resolved.get("novnc_ws_port")  # WebSocket proxy (container 6080)
            vnc_port_val = resolved.get("vnc_port")
            if rpyc_port:
                cmd.extend(["-p", f"{rpyc_port}:18812"])
            else:
                cmd.extend(["-p", "18812"])
            if novnc_port:
                cmd.extend(["-p", f"{novnc_port}:8080"])
            else:
                cmd.extend(["-p", "8080"])
            if novnc_ws_port:
                cmd.extend(["-p", f"{novnc_ws_port}:6080"])
            else:
                cmd.extend(["-p", "6080"])
            # VNC port (container 5901) - expose on host
            if vnc_port_val is not None:
                cmd.extend(["-p", f"{vnc_port_val}:5901"])
            else:
                cmd.extend(["-p", "5901"])

            host = resolved.get("host", resolved.get("ui_host", "0.0.0.0"))
            mt5_login = resolved.get("mt5_login", "")
            mt5_password = resolved.get("mt5_password", "")
            mt5_server = resolved.get("mt5_server", "")
            ui_password = resolved.get("ui_password")
            search_on_init = bool(mt5_login and mt5_password and mt5_server)

            # Environment
            env_vars = [
                f"MT5_LOGIN={mt5_login}",
                f"MT5_PASSWORD={mt5_password}",
                f"MT5_SERVER={mt5_server}",
                f"UI_PASSWORD={ui_password if ui_password is not None else ''}",
                f"UI_HOST={host}",
                "VNC_PORT=5901",
                "NOVNC_PORT=6080",       # Container WebSocket port
            ]
            for env in env_vars:
                cmd.extend(["-e", env])

            # Labels
            cmd.extend(["-l", MANAGED_LABEL])
            cmd.extend(["-l", f"{SERVER_NAME_LABEL}={server_name}"])
            cmd.extend(["-l", f"{SEARCH_ON_INIT_LABEL}={str(search_on_init).lower()}"])
            if mt5_login:
                cmd.extend(["-l", f"{MT5_LOGIN_LABEL}={mt5_login}"])
            if mt5_password:
                cmd.extend(["-l", f"{MT5_PASSWORD_LABEL}={mt5_password}"])
            if mt5_server:
                cmd.extend(["-l", f"{MT5_SERVER_LABEL}={mt5_server}"])

            cmd.append(image)

            result = self._run_docker(cmd, capture=True, silent=True)
            if result.returncode != 0:
                sys.exit(f"Error: Failed to create container for server '{server_name}': {result.stderr.strip()}")

            # Update noVNC defaults.json with actual host WebSocket port
            import time
            time.sleep(2)
            container_info = self._inspect_container(server_name)
            if container_info:
                ports_info = container_info.get("NetworkSettings", {}).get("Ports", {})
                host_ports = {}
                for container_port, bindings in ports_info.items():
                    if bindings:
                        host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])
                ws_host_port = host_ports.get("6080")
                if ws_host_port:
                    self._update_novnc_defaults(server_name, ws_host_port, resolved.get('host', resolved.get('ui_host', '0.0.0.0')))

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
        containers = self._get_managed_containers(all_containers=all)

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
            status = c["status"].split(" ")[0]
            print(f"{c['name']:<20} {status:<15} {rpyc:<8} {novnc:<8} {vnc:<8}")
        return 0

    def inspect(self, name: str) -> int:
        """Inspect a managed MT5 container."""
        info = self._inspect_container(name)
        if not info:
            sys.exit(f"Error: Container '{name}' not found.")

        labels = info.get("Config", {}).get("Labels", {})
        if labels.get("mt5linux.managed") != "true":
            sys.exit(f"Error: Container '{name}' is not a managed MT5 container.")

        ports_info = info.get("NetworkSettings", {}).get("Ports", {})
        host_ports = {}
        for container_port, bindings in ports_info.items():
            if bindings:
                host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])

        print(f"Name: {name}")
        print(f"Status: {info.get('State', {}).get('Status', 'unknown')}")
        print(f"Image: {info.get('Config', {}).get('Image', 'unknown')}")
        print(f"Restart Policy: {info.get('HostConfig', {}).get('RestartPolicy', {}).get('Name', 'unknown')}")
        print(f"Created: {info.get('Created', 'unknown')}")
        print()
        print("Endpoints:")
        print(f"  RPyC: localhost:{host_ports.get('18812', 'not mapped')}")
        print(f"  noVNC: http://localhost:{host_ports.get('8080', 'not mapped')}")
        print(f"  noVNC WebSocket: localhost:{host_ports.get('6080', 'not mapped')}")
        print(f"  VNC: localhost:{host_ports.get('5901', 'not mapped')}")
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
