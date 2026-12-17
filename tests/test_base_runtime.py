from pathlib import Path
from unittest.mock import Mock, patch

from mt5linux._docker_runtime import DockerRuntime
from mt5linux._docker_ops import build_run_command


def test_autostart_maps_host_ui_port_to_internal_http_port(capsys):
    runtime = DockerRuntime.__new__(DockerRuntime)
    runtime._runtime_name = "docker"
    runtime._get_container_by_port = Mock(return_value=None)
    runtime._get_stopped_container_by_port = Mock(return_value=None)
    runtime._get_published_port = Mock(return_value=33057)
    runtime._update_novnc_defaults = Mock()
    runtime._check_image_exists = Mock(return_value=True)
    runtime._run_container = Mock(return_value=True)
    runtime._create_connection_file = Mock()
    runtime._create_controlled_container_file = Mock()
    runtime._delete_connection_file = Mock()
    runtime._list_connection_files = Mock(return_value=[])
    runtime._is_controlled_container = Mock(return_value=False)

    with patch(
        "mt5linux._base_runtime.find_available_port",
        side_effect=[18812, 33057],
    ) as find_available_port:
        runtime.start_container(
            host="192.168.0.100",
            port=18812,
            image="lprett/mt5linux:latest",
            ui_port=33034,
            ui_host="192.168.0.100",
        )

    _, _, ports, env_vars = runtime._run_container.call_args.args
    assert ports["33034:8080"] is None
    assert ports["33057:5901"] is None
    find_available_port.assert_any_call(32768, "192.168.0.100")
    assert runtime.vnc_port == 33057
    runtime._get_published_port.assert_called_once_with("mt5linux-18812", 5901)
    runtime._update_novnc_defaults.assert_called_once_with(
        "mt5linux-18812", 33057, "192.168.0.100"
    )
    assert not any(variable.startswith("NOVNC_PAGE_PORT=") for variable in env_vars)
    assert "NOVNC_WS_HOST_PORT=33057" in env_vars
    output = capsys.readouterr().out
    assert "VNC: 192.168.0.100:33057" in output
    assert "(internal)" not in output


def test_autostart_refreshes_defaults_when_reusing_container():
    runtime = DockerRuntime.__new__(DockerRuntime)
    runtime._runtime_name = "docker"
    runtime._get_container_by_port = Mock(return_value="mt5linux-18812")
    runtime._get_published_port = Mock(return_value=32768)
    runtime._update_novnc_defaults = Mock()
    runtime._create_connection_file = Mock()
    runtime._delete_connection_file = Mock()
    runtime._list_connection_files = Mock(return_value=[])
    runtime._is_controlled_container = Mock(return_value=False)

    runtime.start_container(
        host="192.168.0.100",
        port=18812,
        image="lprett/mt5linux:latest",
        ui_host="192.168.0.100",
    )

    assert runtime.vnc_port == 32768
    runtime._update_novnc_defaults.assert_called_once_with(
        "mt5linux-18812", 32768, "192.168.0.100"
    )


def test_container_startup_script_sets_fixed_novnc_http_port():
    env_script = Path(__file__).parents[1] / "docker" / "src" / "env.sh"
    script = env_script.read_text()
    assert "export VNC_PORT=5901" in script
    assert "export NOVNC_PORT=6080" in script
    assert "export NOVNC_PAGE_PORT=8080" in script
    assert (
        "export NOVNC_WS_HOST_PORT=${NOVNC_WS_HOST_PORT:-$NOVNC_PORT}" in script
    )


def test_novnc_http_server_does_not_cache_dynamic_defaults():
    vnc_script = Path(__file__).parents[1] / "docker" / "src" / "vnc.sh"
    script = vnc_script.read_text()
    assert './http-server --nocache -ip "$NOVNC_PAGE_PORT"' in script
    assert r'\"port\": $NOVNC_WS_HOST_PORT' in script


def test_legacy_runtime_uses_novnc_port_only_as_host_binding():
    runtime = DockerRuntime.__new__(DockerRuntime)
    runtime._check_image_exists = Mock(return_value=True)
    runtime._run_container = Mock(return_value=True)
    runtime._create_controlled_container_file = Mock()

    assert runtime.run(
        port=18812,
        name="mt5linux-test",
        novnc_port=32769,
    )

    _, _, ports, env_vars = runtime._run_container.call_args.args
    assert ports["32769:8080"] is None
    assert not any(
        variable.startswith(("NOVNC_PORT=", "VNC_PORT="))
        for variable in env_vars
    )


def test_docker_run_command_uses_fixed_internal_vnc_ports_without_port_env():
    command = build_run_command(
        image="lprett/mt5linux:latest",
        name="mt5linux-test",
        novnc_port=32768,
        novnc_ws_port=32769,
        vnc_port=32770,
    )
    port_mappings = [
        command[index + 1]
        for index, argument in enumerate(command[:-1])
        if argument == "-p"
    ]
    env_vars = [
        command[index + 1]
        for index, argument in enumerate(command[:-1])
        if argument == "-e"
    ]

    assert "32768:8080" in port_mappings
    assert "32769:6080" in port_mappings
    assert "32770:5901" in port_mappings
    assert not any(
        variable.split("=", 1)[0] in {"NOVNC_PORT", "VNC_PORT", "UI_HOST"}
        for variable in env_vars
    )


def test_server_search_automation_acknowledges_requests():
    automation_script = Path(__file__).parents[1] / "docker" / "src" / "automation.sh"
    script = automation_script.read_text()
    assert 'read -r REQUEST_ID SERVER_NAME < "$WIN_ROOT/server"' in script
    assert '"$WIN_ROOT/server_search_done/$REQUEST_ID"' in script
    assert "printf 'ok'" in script
    assert 'get_search_server_window_id()' in script
    assert '$XDOTOOL windowfocus --sync "$SEARCH_WINDOW_ID"' in script
    assert (
        '$XDOTOOL mousemove --window "$SEARCH_WINDOW_ID" "$INPUT_X" "$INPUT_Y"'
        in script
    )


def test_configured_server_search_runs_before_login_automation():
    docker_src = Path(__file__).parents[1] / "docker" / "src"
    mt5_script = (docker_src / "mt5.sh").read_text()
    main_script = (docker_src / "main.sh").read_text()

    assert "test $FIRST_RUN || return" not in mt5_script
    assert 'search_server_window "$MT5_SERVER"' in mt5_script
    assert main_script.index("wait_for_mt5_and_type_server") < main_script.index(
        "login_automation &"
    )


def test_docker_runtime_reads_actual_vnc_host_port():
    runtime = DockerRuntime.__new__(DockerRuntime)
    inspect_result = Mock(
        returncode=0,
        stdout='{"5901/tcp":[{"HostIp":"0.0.0.0","HostPort":"32768"}]}',
    )
    with patch(
        "mt5linux._docker_runtime.subprocess.run", return_value=inspect_result
    ) as run:
        assert runtime._get_published_port("mt5linux-18812", 5901) == 32768

    assert run.call_args.args[0] == [
        "docker",
        "inspect",
        "--format",
        "{{json .NetworkSettings.Ports}}",
        "mt5linux-18812",
    ]


def test_docker_runtime_writes_external_port_to_defaults_json():
    runtime = DockerRuntime.__new__(DockerRuntime)
    with patch(
        "mt5linux._docker_runtime.subprocess.run",
        return_value=Mock(returncode=0, stderr=""),
    ) as run:
        runtime._update_novnc_defaults(
            "mt5linux-18812", 32768, "192.168.0.100"
        )

    command = run.call_args.args[0]
    assert command[:4] == [
        "docker",
        "exec",
        "mt5linux-18812",
        "sh",
    ]
    assert '"port": 32768' in command[-1]
    assert '"host": "192.168.0.100"' in command[-1]
    assert "curl -fsS http://127.0.0.1:8080/defaults.json" in command[-1]
    assert "> /opt/noVNC/defaults.json" in command[-1]

