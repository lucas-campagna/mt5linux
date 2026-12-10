import atexit
from unittest.mock import Mock

from mt5linux._docker_runtime import DockerRuntime


def test_atexit_cleanup_removes_an_idle_managed_container():
    runtime = DockerRuntime.__new__(DockerRuntime)
    runtime._name = "mt5linux-18812"
    runtime._delete_connection_file = Mock()
    runtime._list_connection_files = Mock(return_value=[])
    runtime._is_controlled_container = Mock(return_value=True)
    runtime._stop_container = Mock(return_value=True)
    runtime._remove_container = Mock(return_value=True)

    runtime._register_atexit_cleanup()
    callback = runtime._atexit_cleanup_callback
    try:
        callback()
    finally:
        atexit.unregister(callback)

    runtime._delete_connection_file.assert_called_once_with()
    runtime._stop_container.assert_called_once_with("mt5linux-18812")
    runtime._remove_container.assert_called_once_with("mt5linux-18812")
