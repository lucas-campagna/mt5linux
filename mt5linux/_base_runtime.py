import atexit
import socket
import subprocess
import threading
import uuid
import weakref
from abc import ABC, abstractmethod
from typing import Optional, Literal


def _is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    """Check if a port is in use on the specified host."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
            return False
        except OSError:
            return True


def find_available_port(start_port: int = 18812, host: str = "127.0.0.1") -> int:
    """
    Find the first available port starting from start_port.

    Args:
        start_port: The port to start checking from (default 18812)
        host: The host to check on (default 127.0.0.1)

    Returns:
        The first available port number
    """
    port = start_port
    while _is_port_in_use(port, host):
        port += 1
    return port


class Runtime(ABC):
    """
    Base class for container runtime operations.
    """

    def __init__(self):
        if not hasattr(self, "_runtime_name"):
            self._runtime_name: Optional[str] = None
        self._uuid = str(uuid.uuid4())
        self._cleanup_started = False
        self._atexit_cleanup_callback = None

    @abstractmethod
    def _create_connection_file(self) -> None:
        """Create a connection file in /tmp/connections/<uuid> inside the container."""
        raise NotImplementedError("Subclasses must implement _create_connection_file()")

    @abstractmethod
    def _delete_connection_file(self) -> None:
        """Delete the connection file in /tmp/connections/<uuid> inside the container."""
        raise NotImplementedError("Subclasses must implement _delete_connection_file()")

    @abstractmethod
    def _list_connection_files(self) -> list[str]:
        """List all connection files in /tmp/connections/."""
        raise NotImplementedError("Subclasses must implement _list_connection_files()")

    @abstractmethod
    def _is_controlled_container(self) -> bool:
        """Check if this container was instantiated using this class or a child class."""
        raise NotImplementedError(
            "Subclasses must implement _is_controlled_container()"
        )

    @abstractmethod
    def _create_controlled_container_file(self) -> None:
        """Create the controlled container file inside the container."""
        raise NotImplementedError(
            "Subclasses must implement _create_controlled_container_file()"
        )

    @abstractmethod
    def _get_published_port(self, name: str, container_port: int) -> Optional[int]:
        """Return the host port published for a container port."""
        raise NotImplementedError(
            "Subclasses must implement _get_published_port()"
        )

    def __del__(self):
        if not self.__dict__.get("_cleanup_started", False):
            self._cleanup_container()

    def _register_atexit_cleanup(self) -> None:
        """Schedule cleanup before interpreter modules are torn down."""
        if getattr(self, "_atexit_cleanup_callback", None) is not None:
            return

        runtime_ref = weakref.ref(self)

        def cleanup_at_exit():
            runtime = runtime_ref()
            if runtime is not None:
                runtime._cleanup_container(at_exit=True)

        self._atexit_cleanup_callback = cleanup_at_exit
        atexit.register(cleanup_at_exit)

    def _cleanup_container(self, at_exit: bool = False) -> None:
        """Release this runtime's connection and remove an idle managed container."""
        if self.__dict__.get("_cleanup_started", False):
            return
        self._cleanup_started = True

        callback = getattr(self, "_atexit_cleanup_callback", None)
        self._atexit_cleanup_callback = None
        if callback is not None and not at_exit:
            atexit.unregister(callback)

        name = getattr(self, "_name", None)
        if not name:
            return

        try:
            self._delete_connection_file()
            if self._list_connection_files() or not self._is_controlled_container():
                return
        except Exception:
            return

        def cleanup_if_idle():
            if not at_exit:
                import time

                time.sleep(5)
            try:
                if (
                    not self._list_connection_files()
                    and self._is_controlled_container()
                ):
                    self.stop(name)
                    self.remove(name)
            except Exception:
                return

        if at_exit:
            cleanup_if_idle()
        else:
            threading.Thread(target=cleanup_if_idle).start()

    @property
    def name(self) -> Optional[str]:
        """Get the runtime name."""
        return self._runtime_name

    @property
    def is_docker(self) -> bool:
        """Check if runtime is docker."""
        return self._runtime_name == "docker"

    @property
    def is_udocker(self) -> bool:
        """Check if runtime is udocker."""
        return self._runtime_name == "udocker"

    @property
    def container_name(self) -> Optional[str]:
        """Get the container name."""
        return getattr(self, "_name", None)

    @property
    def port(self) -> Optional[int]:
        """Get the container port."""
        return getattr(self, "_port", None)

    @property
    def ui_port(self) -> Optional[int]:
        """Get the UI port."""
        return getattr(self, "_ui_port", None)

    @property
    def vnc_port(self) -> Optional[int]:
        """Get the published VNC/WebSocket host port."""
        return getattr(self, "_vnc_port", None)

    @abstractmethod
    def _check_image_exists(self, image: str) -> bool:
        """Check if an image exists locally."""
        pass

    @abstractmethod
    def _pull_image(self, image: str) -> bool:
        """Pull an image."""
        pass

    @abstractmethod
    def _get_container_by_port(self, port: int) -> Optional[str]:
        """Check if a container is running on the specified port."""
        pass

    @abstractmethod
    def _get_stopped_container_by_port(self, port: int) -> Optional[str]:
        """Check if a container is stopped on the specified port."""
        pass

    @abstractmethod
    def _start_existing_container(self, name: str) -> bool:
        """Start an existing container."""
        pass

    @abstractmethod
    def _run_container(
        self, name: str, image: str, ports: dict, env_vars: list
    ) -> bool:
        """Run a container with the given parameters."""
        pass

    def _get_published_port(self, name: str, container_port: int) -> Optional[int]:
        """Return the host port published for a container port, if available."""
        return None

    def _update_novnc_defaults(
        self, name: str, host_port: int, host: str
    ) -> None:
        """Update noVNC's WebSocket endpoint when supported by the runtime."""

    def _sync_novnc_endpoint(self, name: str, host: str) -> None:
        """Use the published WebSocket port in the noVNC page configuration."""
        if not self.is_docker:
            return

        # Get the published WebSocket port (container 6080), not VNC port (5901)
        published_port = self._get_published_port(name, 6080)
        if published_port is not None:
            self._vnc_port = published_port
        if self._vnc_port is None:
            raise RuntimeError(
                f"Could not determine the published VNC/WebSocket port for '{name}'."
            )
        self._update_novnc_defaults(name, self._vnc_port, host)

    def start_container(
        self,
        host: str,
        port: int,
        image: str,
        mt5_login: Optional[str] = None,
        mt5_password: Optional[str] = None,
        mt5_server: Optional[str] = None,
        ui_port: int = None,
        ui_password: str = None,
        ui_host: str = "0.0.0.0",
        vnc_port: Optional[int] = None,
    ):
        """
        Start a container, reusing existing one if available.

        Args:
            host: Host to connect to
            port: Requested port for RPyC connection
            image: Docker image to use
            mt5_login: MT5 account login
            mt5_password: MT5 account password
            mt5_server: MT5 trade server
            ui_port: UI (noVNC) port
            ui_password: UI password
            ui_host: UI (noVNC) host
            vnc_port: Published VNC/WebSocket host port. Auto-selected when omitted.

        Raises:
            RuntimeError: If container fails to start
        """
        container = self._get_container_by_port(port)
        if container:
            self._name = container
            # Get the actual published host port for container port 18812
            published_port = self._get_published_port(container, 18812)
            self._port = published_port if published_port is not None else port
            self._ui_port = None
            self._vnc_port = vnc_port
            self._create_connection_file()
            self._register_atexit_cleanup()
            self._sync_novnc_endpoint(container, ui_host)
            return

        stopped = self._get_stopped_container_by_port(port)
        if stopped:
            print(f"Container '{stopped}' found stopped, starting it...")
            if self._start_existing_container(stopped):
                self._name = stopped
                # Get the actual published host port for container port 18812
                published_port = self._get_published_port(stopped, 18812)
                self._port = published_port if published_port is not None else port
                self._ui_port = None
                self._vnc_port = vnc_port
                self._create_connection_file()
                self._register_atexit_cleanup()
                self._sync_novnc_endpoint(stopped, ui_host)
                return
            raise RuntimeError(f"Failed to start stopped container {stopped}")

        self._ui_port = ui_port if ui_port else find_available_port(8080, host)
        self._ui_host = ui_host
        self._port = find_available_port(port, host)
        self._name = f"mt5linux-{self._port}"
        if vnc_port is None:
            self._vnc_port = find_available_port(32768, host)
            while self._vnc_port in {self._ui_port, self._port}:
                self._vnc_port = find_available_port(self._vnc_port + 1, host)
        else:
            self._vnc_port = vnc_port

        if not self._check_image_exists(image):
            if not self._pull_image(image):
                raise RuntimeError(f"Failed to pull image {image}")

        # WebSocket port for noVNC (auto-assign if not provided)
        if vnc_port is None:
            self._ws_port = find_available_port(32769, host)
            while self._ws_port in {self._ui_port, self._port, self._vnc_port}:
                self._ws_port = find_available_port(self._ws_port + 1, host)
        else:
            self._ws_port = vnc_port + 1 if vnc_port + 1 not in {self._ui_port, self._port, self._vnc_port} else find_available_port(vnc_port + 1, host)

        env_vars = []
        if mt5_login:
            env_vars.append(f"MT5_LOGIN={mt5_login}")
        if mt5_password:
            env_vars.append(f"MT5_PASSWORD={mt5_password}")
        if mt5_server:
            env_vars.append(f"MT5_SERVER={mt5_server}")
        if ui_password:
            env_vars.append(f"UI_PASSWORD={ui_password}")
        env_vars.append(f"NOVNC_HOST={self._ui_host}")
        env_vars.append(f"NOVNC_WS_HOST_PORT={self._ws_port}")

        ports = {
            f"{self._ui_port}:8080": None,
            f"{self._port}:18812": None,
            f"{self._ws_port}:6080": None,
            f"{self._vnc_port}:5901": None,
        }

        print(
            f"No container found on {host}:{port}. "
            f"Creating new container (UI: {self._ui_port}, MT5: {self._port})..."
        )

        if not self._run_container(self._name, image, ports, env_vars):
            raise RuntimeError(f"Failed to create container")

        self._register_atexit_cleanup()
        self._create_controlled_container_file()
        self._sync_novnc_endpoint(self._name, self._ui_host)

        print(f"Container '{self._name}' started")
        print(f"UI: http://{self._ui_host}:{self._ui_port}")
        print(f"noVNC WebSocket: {host}:{self._ws_port}")
        print(f"VNC: {host}:{self._vnc_port}")
        print(f"MT5: port={self._port}")

    def run(
        self,
        port: int,
        name: str,
        image: str = "lprett/mt5linux:local",
        mt5_login: Optional[str] = None,
        mt5_password: Optional[str] = None,
        mt5_server: Optional[str] = None,
        vnc_password: str = None,
        novnc_port: int = None,
    ) -> bool:
        """Run a new container with the specified parameters."""
        if not self._check_image_exists(image):
            if not self._pull_image(image):
                return False

        novnc_port = novnc_port if novnc_port else find_available_port(8080)

        env_vars = []
        if mt5_login:
            env_vars.append(f"MT5_LOGIN={mt5_login}")
        if mt5_password:
            env_vars.append(f"MT5_PASSWORD={mt5_password}")
        if mt5_server:
            env_vars.append(f"MT5_SERVER={mt5_server}")
        if vnc_password:
            env_vars.append(f"UI_PASSWORD={vnc_password}")
        env_vars.append(f"NOVNC_PORT={novnc_port}")

        ports = {
            f"{novnc_port}:8080": None,
            f"{port}:18812": None,
        }

        result = self._run_container(name, image, ports, env_vars)
        if result:
            self._create_controlled_container_file()
        return result

    @abstractmethod
    def _stop_container(self, name: str) -> bool:
        """Stop a container."""
        pass

    def stop(self, name: str) -> bool:
        """Stop a container."""
        return self._stop_container(name)

    @abstractmethod
    def _remove_container(self, name: str) -> bool:
        """Remove a container."""
        pass

    def remove(self, name: str) -> bool:
        """Remove a container."""
        return self._remove_container(name)

    @abstractmethod
    def _get_container_status(self, name: str) -> str:
        """Get the status of a container."""
        pass

    def status(self, name: str) -> str:
        """Get the status of a container."""
        return self._get_container_status(name)
