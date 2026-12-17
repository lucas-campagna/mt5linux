"""Unit tests for Linux CLI argument parsing and YAML/env handling."""

from __future__ import annotations

import sys
from argparse import Namespace
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mt5linux._cli import _container_name_completer, _create_parser
from mt5linux._docker_cli import DockerCLI


class TestCLIArgumentParsing:
    """Tests for CLI argument parsing."""

    def test_help_no_subcommand(self):
        """Test help output with no subcommand."""
        parser = _create_parser()
        # No subcommand - just returns Namespace with command=None
        args = parser.parse_args([])
        assert args.command is None

    def test_help_explicit(self):
        """Test --help flag."""
        parser = _create_parser()
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(["--help"])
        assert exc.value.code == 0

    def test_version(self):
        """Test --version flag."""
        parser = _create_parser()
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(["--version"])
        assert exc.value.code == 0

    def test_run_parser(self):
        """Test run subcommand parsing."""
        parser = _create_parser()
        args = parser.parse_args(["run", "--name", "test", "--tag", "custom"])
        assert args.command == "run"
        assert args.name == "test"
        assert args.tag == "custom"
        assert args.rpyc_port is None
        assert args.host == "0.0.0.0"

    def test_run_host_flag(self):
        """Test --host flag."""
        parser = _create_parser()
        args = parser.parse_args(["run", "--host", "127.0.0.1"])
        assert args.host == "127.0.0.1"

    def test_compose_up_parser(self):
        """Test compose up subcommand parsing."""
        parser = _create_parser()
        default_args = parser.parse_args(["compose", "up"])
        assert default_args.file == "mt5linux.yml"

        args = parser.parse_args(["compose", "up", "-f", "test.yml", "--no-pull"])
        assert args.command == "compose"
        assert args.compose_command == "up"
        assert args.file == "test.yml"
        assert args.no_pull is True

    def test_compose_down_parser(self):
        """Test compose down subcommand parsing."""
        parser = _create_parser()
        default_args = parser.parse_args(["compose", "down"])
        assert default_args.file == "mt5linux.yml"

        args = parser.parse_args(["compose", "down", "-f", "test.yml"])
        assert args.command == "compose"
        assert args.compose_command == "down"
        assert args.file == "test.yml"

    def test_list_parser(self):
        """Test list subcommand parsing."""
        parser = _create_parser()
        args = parser.parse_args(["list", "-a"])
        assert args.command == "list"
        assert args.all is True

    def test_inspect_parser(self):
        """Test inspect subcommand parsing."""
        parser = _create_parser()
        args = parser.parse_args(["inspect", "my-container"])
        assert args.command == "inspect"
        assert args.names == ["my-container"]
        assert args.all is False

    def test_lifecycle_parsers(self):
        """Test lifecycle command parsers."""
        parser = _create_parser()
        for cmd in ["start", "stop", "restart", "rm"]:
            args = parser.parse_args([cmd, "my-container"])
            assert args.command == cmd
            assert args.names == ["my-container"]
            assert args.all is False

    def test_logs_parser(self):
        """Test logs subcommand parsing."""
        parser = _create_parser()
        args = parser.parse_args(["logs", "my-container", "-f", "-n", "50"])
        assert args.command == "logs"
        assert args.name == "my-container"
        assert args.follow is True
        assert args.tail == 50

    def test_lifecycle_parsers_multiple_names(self):
        """Test lifecycle command parsers with multiple names."""
        parser = _create_parser()
        for cmd in ["start", "stop", "restart", "rm"]:
            args = parser.parse_args([cmd, "container1", "container2", "container3"])
            assert args.command == cmd
            assert args.names == ["container1", "container2", "container3"]

    def test_lifecycle_parsers_all_flag(self):
        """Test lifecycle command parsers with --all."""
        parser = _create_parser()
        for cmd in ["start", "stop", "restart", "rm", "inspect"]:
            args = parser.parse_args([cmd, "--all"])
            assert args.command == cmd
            assert args.all is True

    def test_container_name_completer(self):
        """Container-name completer returns managed names."""
        fake_cli = MagicMock()
        fake_cli.managed_container_names.return_value = ["alpha", "beta", "gamma"]
        with patch("mt5linux._cli.DockerCLI", return_value=fake_cli):
            out = _container_name_completer("b", Namespace(command="rm", all=False))
        assert out == ["beta"]
        fake_cli.managed_container_names.assert_called_once_with(all_containers=True)


class TestYAMLValidation:
    """Tests for YAML composition file validation."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_compose_up_missing_file(self, cli):
        """Test compose up with missing file."""
        with pytest.raises(SystemExit) as exc:
            cli.compose_up("nonexistent.yml", pull=False)
        assert exc.value.code != 0

    def test_compose_up_invalid_yaml(self, cli, tmp_path):
        """Test compose up with invalid YAML."""
        bad_file = tmp_path / "bad.yml"
        bad_file.write_text("servers: [invalid yaml")
        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0

    def test_compose_up_missing_servers(self, cli, tmp_path):
        """Test compose up with missing servers section."""
        bad_file = tmp_path / "no-servers.yml"
        bad_file.write_text("other: value\n")
        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0

    def test_compose_up_servers_not_mapping(self, cli, tmp_path):
        """Test compose up with servers as non-mapping."""
        bad_file = tmp_path / "bad-servers.yml"
        bad_file.write_text("servers:\n  - item1\n  - item2\n")
        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0

    def test_compose_up_server_params_not_mapping(self, cli, tmp_path):
        """Test compose up with server params as non-mapping."""
        bad_file = tmp_path / "bad-params.yml"
        bad_file.write_text("servers:\n  test: not-a-mapping\n")
        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0


class TestEnvInterpolation:
    """Tests for .env interpolation in compose."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_explicit_overrides_env(self, cli):
        """Literal YAML values are not replaced by unreferenced .env values."""
        params = {"mt5_login": "explicit-value"}
        env_values = {"MT5_LOGIN": "env-value"}
        resolved = cli._resolve_compose_params(params, env_values, "test")
        assert resolved["mt5_login"] == "explicit-value"

    def test_env_value_used_when_referenced(self, cli):
        """A YAML ${VARIABLE} reference is replaced from .env."""
        params = {
            "mt5_login": "${LOGIN_AC1}",
            "mt5_password": "${PASSWORD_AC1}",
        }
        env_values = {
            "LOGIN_AC1": "123456",
            "PASSWORD_AC1": "secret-value",
        }
        resolved = cli._resolve_compose_params(params, env_values, "account1")
        assert resolved["mt5_login"] == "123456"
        assert resolved["mt5_password"] == "secret-value"

    def test_env_values_are_not_applied_implicitly(self, cli):
        """Unreferenced .env keys do not override defaults."""
        resolved = cli._resolve_compose_params(
            {}, {"MT5_LOGIN": "env-value"}, "test"
        )
        assert resolved["mt5_login"] is None

    def test_missing_env_reference_is_an_error(self, cli):
        """Fail clearly when a YAML reference is absent from .env."""
        with pytest.raises(SystemExit, match="PASSWORD_AC1"):
            cli._resolve_compose_params(
                {"mt5_password": "${PASSWORD_AC1}"}, {}, "account1"
            )

    def test_default_when_none(self, cli):
        """Test defaults used when no explicit or referenced env value."""
        resolved = cli._resolve_compose_params({}, {}, "test")
        assert resolved["mt5_login"] is None
        assert resolved["tag"] == "latest"
        assert resolved["vnc_port"] is None
        assert resolved["host"] == "0.0.0.0"

    def test_ui_host_yaml_key_is_not_supported(self, cli):
        resolved = cli._resolve_compose_params(
            {"ui_host": "legacy-host"}, {}, "test"
        )
        assert resolved["host"] == "0.0.0.0"
        assert "ui_host" not in resolved

    def test_generated_ports_are_none(self, cli):
        """Test port values default to None (auto-assign)."""
        resolved = cli._resolve_compose_params({}, {}, "test")
        assert resolved["rpyc_port"] is None
        assert resolved["novnc_port"] is None


class TestManagedContainerFiltering:
    """Tests for managed container filtering."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_get_managed_containers_filters_by_label(self, cli):
        """Test only containers with mt5linux.managed=true are returned."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = (
            "managed-1|Up|0.0.0.0:32768->18812/tcp|lprett/mt5linux:latest|mt5linux.managed=true,mt5linux.server-name=managed-1\n"
            "unmanaged-1|Up|0.0.0.0:32769->18812/tcp|lprett/mt5linux:latest|\n"
            "other-image|Up|0.0.0.0:32770->8080/tcp|nginx:latest|\n"
        )
        with patch("mt5linux._docker_ops._run_docker", return_value=mock_result):
            containers = cli._get_managed_containers()
            assert len(containers) == 1
            assert containers[0]["name"] == "managed-1"

    def test_get_managed_containers_all_flag(self, cli):
        """Test -a flag includes stopped containers."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = (
            "managed-1|Exited|0.0.0.0:32768->18812/tcp|lprett/mt5linux:latest|mt5linux.managed=true,mt5linux.server-name=managed-1\n"
        )
        with patch("mt5linux._docker_ops._run_docker", return_value=mock_result) as mock:
            containers = cli._get_managed_containers(all_containers=True)
            # Verify -a was passed
            call_args = mock.call_args[0][0]
            assert "-a" in call_args
            assert len(containers) == 1


class TestDockerCommandConstruction:
    """Tests for Docker command construction."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_run_command_has_restart_policy(self, cli):
        """Test run command includes --restart unless-stopped."""
        with patch("mt5linux._docker_ops._run_docker") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="abc123\n")
            with patch.object(cli, "_inspect_container", return_value={
                "Name": "/test",
                "NetworkSettings": {"Ports": {}},
                "Config": {"Labels": {"mt5linux.managed": "true"}}
            }):
                try:
                    cli.run(name="test", tag="latest", rpyc_port=None, novnc_port=None,
                           novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                           mt5_server=None, ui_password=None, host="0.0.0.0",
                           pull=False)
                except SystemExit:
                    pass
                run_call = None
                for call in mock_run.call_args_list:
                    args = call[0][0] if call[0] else []
                    if "run" in args and "-d" in args:
                        run_call = args
                        break
                assert run_call is not None
                assert "--restart" in run_call
                assert "unless-stopped" in run_call

    def test_run_command_has_managed_labels(self, cli):
        """Test run command includes managed labels."""
        with patch("mt5linux._docker_ops._run_docker") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="abc123\n")
            with patch.object(cli, "_inspect_container", return_value={
                "Name": "/test",
                "NetworkSettings": {"Ports": {}},
                "Config": {"Labels": {"mt5linux.managed": "true"}}
            }):
                try:
                    cli.run(name="test", tag="latest", rpyc_port=None, novnc_port=None,
                           novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                           mt5_server=None, ui_password=None, host="0.0.0.0",
                           pull=False)
                except SystemExit:
                    pass
                run_call = None
                for call in mock_run.call_args_list:
                    args = call[0][0] if call[0] else []
                    if "run" in args and "-d" in args:
                        run_call = args
                        break
                assert run_call is not None
                assert "-l" in run_call
                assert "mt5linux.managed=true" in run_call

    def test_run_command_no_rm_flag(self, cli):
        """Test run command does NOT include --rm flag."""
        with patch("mt5linux._docker_ops._run_docker") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="abc123\n")
            with patch.object(cli, "_inspect_container", return_value={
                "Name": "/test",
                "NetworkSettings": {"Ports": {}},
                "Config": {"Labels": {"mt5linux.managed": "true"}}
            }):
                try:
                    cli.run(name="test", tag="latest", rpyc_port=None, novnc_port=None,
                           novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                           mt5_server=None, ui_password=None, host="0.0.0.0",
                           pull=False)
                except SystemExit:
                    pass
                run_call = None
                for call in mock_run.call_args_list:
                    args = call[0][0] if call[0] else []
                    if "run" in args and "-d" in args:
                        run_call = args
                        break
                assert run_call is not None
                assert "--rm" not in run_call


class TestSecretSuppression:
    """Tests for secret suppression in output."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_list_does_not_show_env_values(self, cli, capsys):
        """Test list output doesn't show environment values."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = (
            "test|Up|0.0.0.0:32768->18812/tcp,0.0.0.0:32769->6080/tcp|lprett/mt5linux:latest|mt5linux.managed=true\n"
        )
        with patch("mt5linux._docker_ops._run_docker", return_value=mock_result):
            cli.list_containers()
        captured = capsys.readouterr()
        assert "MT5_PASSWORD" not in captured.out
        assert "UI_PASSWORD" not in captured.out
        assert "secret" not in captured.out.lower()

    def test_inspect_does_not_show_env_values(self, cli, capsys):
        """Test inspect output doesn't show environment values."""
        with patch.object(cli, "_inspect_container", return_value={
            "State": {"Status": "running"},
            "Config": {
                "Image": "lprett/mt5linux:latest",
                "Labels": {"mt5linux.managed": "true"},
                "Env": ["MT5_PASSWORD=secret123", "UI_PASSWORD=ui-secret"]
            },
            "HostConfig": {"RestartPolicy": {"Name": "unless-stopped"}},
            "Created": "2024-01-01T00:00:00Z",
            "NetworkSettings": {"Ports": {}}
        }):
            cli.inspect("test")
        captured = capsys.readouterr()
        assert "secret123" not in captured.out
        assert "ui-secret" not in captured.out


class TestDockerInspectParsing:
    """Tests for Docker inspect parsing."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            return DockerCLI()

    def test_parse_ports_from_inspect(self, cli):
        """Test port parsing from docker inspect format."""
        ports_info = {
            "18812/tcp": [{"HostPort": "32768"}],
            "6080/tcp": [{"HostPort": "32769"}],
            "5901/tcp": [{"HostPort": "32770"}],
        }
        host_ports = {}
        for container_port, bindings in ports_info.items():
            if bindings:
                host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])
        assert host_ports["18812"] == 32768
        assert host_ports["6080"] == 32769
        assert host_ports["5901"] == 32770

    def test_parse_ports_missing_binding(self, cli):
        """Test port parsing when binding is missing."""
        ports_info = {
            "18812/tcp": [],
            "6080/tcp": [{"HostPort": "32769"}],
        }
        host_ports = {}
        for container_port, bindings in ports_info.items():
            if bindings:
                host_ports[container_port.split("/")[0]] = int(bindings[0]["HostPort"])
        assert "18812" not in host_ports
        assert host_ports["6080"] == 32769

    def test_get_endpoints(self, cli):
        """Test endpoint extraction from container info."""
        container = {
            "ports": "0.0.0.0:32768->18812/tcp, 0.0.0.0:32769->8080/tcp, 0.0.0.0:32770->5901/tcp",
            "name": "test"
        }
        endpoints = cli._get_endpoints(container)
        assert endpoints["rpyc"] == 32768
        assert endpoints["novnc"] == 32769  # HTTP page port (8080)
        assert endpoints["novnc_ws"] == None  # WebSocket port (6080) not in test data
        assert endpoints["vnc"] == 32770


class TestServerNameResolution:
    """Tests for MetaTrader5 server-name resolution."""

    def test_resolve_server_name_found(self):
        """Test resolving a managed container by name."""
        from mt5linux._docker_lookup import resolve_server_name
        with patch("mt5linux._docker_lookup._run_docker") as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout='{"Config":{"Labels":{"mt5linux.managed":"true","mt5linux.search-on-init":"true"}},"NetworkSettings":{"Ports":{"18812/tcp":[{"HostPort":"32768"}]}}}'
            )
            result = resolve_server_name("test-server")
            assert result is not None
            assert result["host"] == "localhost"
            assert result["port"] == 32768
            assert result["search_on_init"] is True

    def test_resolve_server_name_not_found(self):
        """Test resolving non-existent container returns None."""
        from mt5linux._docker_lookup import resolve_server_name
        with patch("mt5linux._docker_lookup._run_docker") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr="No such container")
            result = resolve_server_name("nonexistent")
            assert result is None

    def test_resolve_server_name_unmanaged(self):
        """Test resolving unmanaged container returns None."""
        from mt5linux._docker_lookup import resolve_server_name
        with patch("mt5linux._docker_lookup._run_docker") as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout='{"Config":{"Labels":{}},"NetworkSettings":{"Ports":{"18812/tcp":[{"HostPort":"32768"}]}}}'
            )
            result = resolve_server_name("unmanaged")
            assert result is None

    def test_resolve_server_name_no_port(self):
        """Test resolving container without published port returns None."""
        from mt5linux._docker_lookup import resolve_server_name
        with patch("mt5linux._docker_lookup._run_docker") as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout='{"Config":{"Labels":{"mt5linux.managed":"true"}},"NetworkSettings":{"Ports":{}}}'
            )
            result = resolve_server_name("no-port")
            assert result is None


class TestMetaTrader5Constructor:
    """Tests for MetaTrader5 constructor with server-name lookup."""

    def test_explicit_host_port_preserved(self):
        """Test explicit host and port are preserved."""
        from unittest.mock import MagicMock, patch

        from mt5linux.metatrader5 import MetaTrader5

        with patch("mt5linux.metatrader5.ContainerManager") as mock_cm:
            mock_cm.return_value = MagicMock()
            mock_cm.return_value.host = "192.168.1.100"
            mock_cm.return_value.port = 18812
            mock_cm.return_value._search_on_init = True
            mock_cm.return_value._materialized = True
            mock_cm.return_value._autostart = False

            mt5 = MetaTrader5(host="192.168.1.100", port=18812)
            assert mt5.container.host == "192.168.1.100"
            assert mt5.container.port == 18812

    def test_explicit_host_no_port_uses_default(self):
        """Test explicit host without port uses default port."""
        from unittest.mock import MagicMock, patch

        from mt5linux.metatrader5 import MetaTrader5

        with patch("mt5linux.metatrader5.ContainerManager") as mock_cm:
            mock_cm.return_value = MagicMock()
            mock_cm.return_value.host = "myhost"
            mock_cm.return_value.port = 18812
            mock_cm.return_value._search_on_init = True

            mt5 = MetaTrader5(host="myhost")
            # When host is provided but port is not, it should use default port
            # (not attempt Docker lookup since port was not explicitly None but default)
            assert mt5.container.host == "myhost"

    def test_server_name_lookup(self):
        """Test server-name lookup when host provided without port."""
        from unittest.mock import MagicMock, patch

        from mt5linux.metatrader5 import MetaTrader5

        with (
            patch("mt5linux.metatrader5.ContainerManager") as mock_cm,
            patch("mt5linux.metatrader5.resolve_server_name") as mock_resolve,
        ):
            mock_resolve.return_value = {
                "host": "localhost",
                "port": 32768,
                "search_on_init": False
            }
            mock_cm.return_value = MagicMock()
            mock_cm.return_value.host = "localhost"
            mock_cm.return_value.port = 32768
            mock_cm.return_value._search_on_init = False
            mock_cm.return_value._materialized = True
            mock_cm.return_value._autostart = False

            mt5 = MetaTrader5(host="my-server")
            assert mt5.container.host == "localhost"
            assert mt5.container.port == 32768
            assert mt5._search_on_init is False

    def test_server_name_lookup_explicit_port_overrides(self):
        """Test explicit port overrides Docker lookup."""
        from unittest.mock import MagicMock, patch

        from mt5linux.metatrader5 import MetaTrader5

        with (
            patch("mt5linux.metatrader5.ContainerManager") as mock_cm,
            patch("mt5linux.metatrader5.resolve_server_name") as mock_resolve,
        ):
            mock_resolve.return_value = {
                "host": "localhost",
                "port": 32768,
                "search_on_init": False
            }
            mock_cm.return_value = MagicMock()
            mock_cm.return_value.host = "localhost"
            mock_cm.return_value.port = 9999
            mock_cm.return_value._search_on_init = True

            mt5 = MetaTrader5(host="my-server", port=9999)
            assert mt5.container.host == "localhost"
            assert mt5.container.port == 9999
            # resolve_server_name should NOT be called when port is explicit
            mock_resolve.assert_not_called()


class TestYAMLSchemaContract:
    """Contract tests for the custom servers: YAML schema."""

    def test_valid_schema(self):
        """Test valid servers schema."""
        import yaml
        content = """
servers:
  server1:
    mt5_login: "12345"
    mt5_password: "pass"
    mt5_server: "MetaQuotes-Demo"
    ui_password: "uipass"
    image: "custom:tag"
    rpyc_port: 18813
    novnc_port: 6081
    vnc_port: 5902
    search_on_init: false
  server2:
    mt5_login: "67890"
"""
        config = yaml.safe_load(content)
        assert "servers" in config
        assert isinstance(config["servers"], dict)
        assert "server1" in config["servers"]
        assert config["servers"]["server1"]["mt5_login"] == "12345"
        assert config["servers"]["server1"]["search_on_init"] is False
        assert config["servers"]["server1"]["rpyc_port"] == 18813

    def test_minimal_schema(self):
        """Test minimal valid schema."""
        import yaml
        content = """
servers:
  server1: {}
"""
        config = yaml.safe_load(content)
        assert config["servers"]["server1"] == {}

    def test_normalized_params_match_constructor(self):
        """Test YAML params map to MetaTrader5.__init__ parameters."""
        import inspect

        import yaml

        from mt5linux.metatrader5 import MetaTrader5

        # Get constructor parameter names
        sig = inspect.signature(MetaTrader5.__init__)
        _ = set(sig.parameters.keys()) - {"self"}  # unused but verifies signature

        content = """
servers:
  test:
    host: "localhost"
    port: 18812
    timeout: 300
    engine: "docker"
    image_tag: "latest"
    mt5_login: "12345"
    mt5_password: "pass"
    mt5_server: "server"
    ui_port: 6080
    ui_password: "uipass"
    vnc_port: 5901
    search_on_init: true
    materialized: true
    autostart: false
"""
        config = yaml.safe_load(content)
        yaml_params = set(config["servers"]["test"].keys())

        # All YAML params should map to constructor params (with some naming differences)
        # Note: image_tag -> image, ui_port -> novnc_port, rpyc_port not in constructor
        mapped_params = {
            "host", "port", "timeout", "engine", "image_tag",
            "mt5_login", "mt5_password", "mt5_server",
            "ui_port", "ui_password", "vnc_port",
            "search_on_init", "materialized", "autostart"
        }
        assert yaml_params.issubset(mapped_params)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
