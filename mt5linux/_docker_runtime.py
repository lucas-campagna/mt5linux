"""Docker container runtime operations."""

import json
import shlex
import subprocess
from typing import Optional

from mt5linux._base_runtime import Runtime
from mt5linux._docker_ops import (
    _is_docker_available,
    image_exists,
    pull_image_if_missing,
    get_published_port,
    update_novnc_defaults,
    _run_docker,
)


class DockerRuntime(Runtime):
    """
    Docker container runtime operations.
    """

    def __init__(self):
        if not _is_docker_available():
            raise RuntimeError(
                "Docker is not available. Please install Docker.")
        self._runtime_name = "docker"
        super().__init__()

    def _check_image_exists(self, image: str) -> bool:
        """Check if a Docker image exists locally."""
        return image_exists(image)

    def _pull_image(self, image: str) -> bool:
        """Pull a Docker image."""
        try:
            print(f"Pulling Docker image '{image}'...")
            result = _run_docker(["pull", image], capture=True)
            if result.returncode != 0:
                print(f"Failed to pull image: {result.stderr}")
            return result.returncode == 0
        except Exception:
            return False

    def _get_container_by_port(self, port: int) -> Optional[str]:
        """Check if a Docker container is running on the specified port by image and port."""
        try:
            result = _run_docker(
                ["ps", "--format", "{{.Names}}|{{.Ports}}|{{.Image}}"],
                capture=True,
            )
            if result.returncode != 0:
                return None

            for line in result.stdout.strip().split("\n"):
                parts = line.split("|")
                if len(parts) < 3:
                    continue
                name, ports, image = parts
                if not image.startswith("lprett/mt5linux:"):
                    continue
                if (
                    f":{port}" in ports
                    or f"{port}/tcp" in ports
                    or f"{port}/udp" in ports
                ):
                    return name
            return None
        except Exception:
            return None

    def _get_stopped_container_by_port(self, port: int) -> Optional[str]:
        """Check if a Docker container is stopped on the specified port by image and port."""
        try:
            result = _run_docker(
                ["ps", "-a", "--format", "{{.Names}}|{{.Ports}}|{{.Image}}"],
                capture=True,
            )
            if result.returncode != 0:
                return None

            for line in result.stdout.strip().split("\n"):
                parts = line.split("|")
                if len(parts) < 3:
                    continue
                name, ports, image = parts
                if not image.startswith("lprett/mt5linux:"):
                    continue
                if (
                    f":{port}" in ports
                    or f"{port}/tcp" in ports
                    or f"{port}/udp" in ports
                ):
                    return name
            return None
        except Exception:
            return None

    def _start_existing_container(self, name: str) -> bool:
        """Start an existing container."""
        result = _run_docker(["start", name], capture=True)
        return result.returncode == 0

    def _run_container(
        self, name: str, image: str, ports: dict, env_vars: list
    ) -> bool:
        """Run a container with the given parameters."""
        cmd = ["run", "-d", "--restart", "unless-stopped", "--name", name]
        for port_map in ports:
            cmd.extend(["-p", port_map])
        cmd.extend([f"-e{e}" for e in env_vars])
        cmd.append(image)

        result = _run_docker(cmd, capture=True)
        if result.returncode == 0:
            self._create_connection_file()
        return result.returncode == 0

    def _get_published_port(self, name: str, container_port: int) -> int | None:
        """Return Docker's host port for a published container port."""
        return get_published_port(name, container_port)

    def _update_novnc_defaults(
        self, name: str, host_port: int, host: str
    ) -> None:
        """Set noVNC's WebSocket endpoint to the externally published port."""
        update_novnc_defaults(name, host_port, host)

    def _create_connection_file(self) -> None:
        """Create a connection file in /tmp/connections/<uuid> inside the container."""
        conn_path = "/tmp/connections"
        subprocess.run(
            [
                "docker",
                "exec",
                self._name,
                "sh",
                "-c",
                f"mkdir -p {conn_path} && touch {conn_path}/{self._uuid}",
            ],
            check=True,
        )

    def _delete_connection_file(self) -> None:
        """Delete the connection file in /tmp/connections/<uuid> inside the container."""
        conn_path = "/tmp/connections"
        subprocess.run(
            [
                "docker",
                "exec",
                self._name,
                "sh",
                "-c",
                f"rm -f {conn_path}/{self._uuid}",
            ],
            check=True,
        )

    def _list_connection_files(self) -> list[str]:
        """List all connection files in /tmp/connections/ inside the container."""
        conn_path = "/tmp/connections"
        result = _run_docker(
            ["docker", "exec", self._name, "sh", "-c", f"ls -1 {conn_path}"],
            capture=True,
        )
        if result.returncode != 0:
            return []
        return [f for f in result.stdout.strip().split("\n") if f]

    def _is_controlled_container(self) -> bool:
        """Check if this container was instantiated using this class or a child class."""
        result = _run_docker(
            [
                "docker",
                "exec",
                self._name,
                "sh",
                "-c",
                "[ -f /tmp/controlled_container ]",
            ],
            capture=True,
        )
        return result.returncode == 0

    def _create_controlled_container_file(self) -> None:
        """Create the controlled container file inside the container."""
        _run_docker(
            [
                "exec",
                self._name,
                "sh",
                "-c",
                "touch /tmp/controlled_container",
            ],
            check=True,
        )

    def _stop_container(self, name: str) -> bool:
        """Stop a container."""
        result = _run_docker(["stop", name], capture=True)
        return result.returncode == 0

    def _remove_container(self, name: str) -> bool:
        """Remove a container."""
        result = _run_docker(["rm", name], capture=True)
        return result.returncode == 0

    def _get_container_status(self, name: str) -> str:
        """Get the status of a container."""
        result = _run_docker(
            ["inspect", "--format", "{{.State.Status}}", name],
            capture=True,
        )
        if result.returncode != 0:
            return "not found"
        return result.stdout.strip()