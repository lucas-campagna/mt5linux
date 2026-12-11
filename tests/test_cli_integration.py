"""Integration tests for Linux CLI with mocked Docker subprocess boundaries."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mt5linux._docker_cli import DockerCLI


class TestCLIIntegration:
    """Integration tests for CLI commands with mocked Docker."""

    @pytest.fixture
    def cli(self):
        """Create a CLI instance with mocked Docker check."""
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            yield DockerCLI()

    @pytest.fixture
    def mock_docker(self, cli):
        """Mock the _run_docker method."""
        with patch("mt5linux._docker_ops._run_docker") as mock:
            yield mock

    def test_run_happy_path(self, cli, mock_docker):
        """Test run command happy path."""
        # Mock: check for existing container (none)
        # Mock: image missing locally, then pull image
        # Mock: run container
        # Mock: inspect container
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check (no existing)
            MagicMock(returncode=1, stdout=""),  # image inspect (missing)
            MagicMock(returncode=0, stdout=""),  # pull
            MagicMock(returncode=0, stdout="container-id\n"),  # run
            MagicMock(returncode=0, stdout=json.dumps({
                "Name": "/test-run",
                "NetworkSettings": {
                    "Ports": {
                        "18812/tcp": [{"HostPort": "32768"}],
                        "8080/tcp": [{"HostPort": "32769"}],
                        "6080/tcp": [{"HostPort": "32770"}],
                        "5901/tcp": [{"HostPort": "32771"}],
                    }
                },
                "Config": {"Labels": {"mt5linux.managed": "true"}},
            })),  # inspect for ports
            MagicMock(returncode=0, stdout=""),  # exec -d for background updater
        ]

        result = cli.run(
            name="test-run", tag="latest", rpyc_port=None, novnc_port=None,
            novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
            mt5_server=None, ui_password=None, host="0.0.0.0",
            pull=True
        )

        assert result == 0
        # Verify docker run was called with correct args
        run_call = mock_docker.call_args_list[3]
        args = run_call[0][0]
        assert "run" in args
        assert "--restart" in args
        assert "unless-stopped" in args
        assert "--name" in args
        assert "test-run" in args
        assert "-p" in args
        assert "18812" in args[args.index("-p") + 1]
        # Check that both noVNC ports (8080 HTTP, 6080 WebSocket) are mapped
        port_mappings = [args[i+1] for i, a in enumerate(args) if a == "-p"]
        # When no host port is specified, Docker shows just the container port (e.g., "8080")
        # When host port is specified, it shows "host_port:container_port" (e.g., "32769:8080")
        assert any(p == "8080" or p.endswith(":8080") for p in port_mappings), f"HTTP page port 8080 should be mapped, got {port_mappings}"
        assert any(p == "6080" or p.endswith(":6080") for p in port_mappings), f"WebSocket port 6080 should be mapped, got {port_mappings}"

    def test_run_duplicate_name_error(self, cli, mock_docker):
        """Test run command fails on duplicate name."""
        mock_docker.return_value = MagicMock(returncode=0, stdout="existing-name\n")

        with pytest.raises(SystemExit) as exc:
            cli.run(
                name="existing-name", tag="latest", rpyc_port=None, novnc_port=None,
                novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                mt5_server=None, ui_password=None, host="0.0.0.0",
                pull=True
            )
        assert exc.value.code != 0
        assert "already exists" in str(exc.value)

    def test_run_pull_failure(self, cli, mock_docker):
        """Test run command fails on pull failure."""
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check (no existing)
            MagicMock(returncode=1, stdout=""),  # image inspect (missing)
            MagicMock(returncode=1, stderr="pull failed"),  # pull fails
        ]

        with pytest.raises(SystemExit) as exc:
            cli.run(
                name="test-run", tag="latest", rpyc_port=None, novnc_port=None,
                novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                mt5_server=None, ui_password=None, host="0.0.0.0",
                pull=True
            )
        assert exc.value.code != 0
        assert "Failed to pull image" in str(exc.value)

    def test_run_container_creation_failure(self, cli, mock_docker):
        """Test run command fails on container creation failure."""
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check
            MagicMock(returncode=1, stdout=""),  # image inspect (missing)
            MagicMock(returncode=0, stdout=""),  # pull
            MagicMock(returncode=1, stderr="creation failed"),  # run fails
        ]

        with pytest.raises(SystemExit) as exc:
            cli.run(
                name="test-run", tag="latest", rpyc_port=None, novnc_port=None,
                novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                mt5_server=None, ui_password=None, host="0.0.0.0",
                pull=True
            )
        assert exc.value.code != 0
        assert "Failed to create container" in str(exc.value)

    def test_run_no_pull(self, cli, mock_docker):
        """Test run command with --no-pull."""
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check
            MagicMock(returncode=0, stdout="container-id\n"),  # run (no pull)
            MagicMock(returncode=0, stdout=json.dumps({
                "Name": "/test-run",
                "NetworkSettings": {
                    "Ports": {
                        "6080/tcp": [{"HostPort": "32768"}],
                    }
                },
                "Config": {"Labels": {"mt5linux.managed": "true"}},
            })),  # inspect with WebSocket port
            MagicMock(returncode=0, stdout=""),  # exec -d for background updater
        ]

        result = cli.run(
            name="test-run", tag="latest", rpyc_port=None, novnc_port=None,
            novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
            mt5_server=None, ui_password=None, host="0.0.0.0",
            pull=False
        )

        assert result == 0
        # Should not have called pull: ps, run, inspect, exec = 4 calls
        assert mock_docker.call_count == 4

    def test_run_skips_pull_when_image_exists_locally(self, cli, mock_docker):
        """Do not pull when the image already exists locally."""
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check
            MagicMock(returncode=0, stdout=""),  # image inspect (exists)
            MagicMock(returncode=0, stdout="container-id\n"),  # run
            MagicMock(returncode=0, stdout=json.dumps({
                "Name": "/test-run",
                "NetworkSettings": {"Ports": {}},
                "Config": {"Labels": {"mt5linux.managed": "true"}},
            })),  # inspect
            MagicMock(returncode=0, stdout=""),  # exec -d
        ]

        result = cli.run(
            name="test-run", tag="latest", rpyc_port=None, novnc_port=None,
            novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
            mt5_server=None, ui_password=None, host="0.0.0.0",
            pull=True
        )

        assert result == 0
        docker_commands = [call.args[0] for call in mock_docker.call_args_list]
        assert ["image", "inspect", "lprett/mt5linux:latest"] in docker_commands
        assert ["pull", "lprett/mt5linux:latest"] not in docker_commands

    def test_compose_up_happy_path(self, cli, mock_docker, tmp_path):
        """Test compose up happy path with multiple servers."""
        # Create a test YAML file
        yaml_file = tmp_path / "compose.yml"
        yaml_file.write_text("""
servers:
  server1:
    mt5_login: "12345"
  server2:
    mt5_login: "67890"
""")

        # Mock sequence for each server: image inspect (missing), pull, run, inspect, exec -d
        exec_response = MagicMock(returncode=0, stdout="")
        inspect_response = MagicMock(returncode=0, stdout=json.dumps({
            "NetworkSettings": {
                "Ports": {
                    "8080/tcp": [{"HostPort": "32768"}],
                    "6080/tcp": [{"HostPort": "32769"}],
                }
            },
            "Config": {"Labels": {"mt5linux.managed": "true"}},
        }))
        mock_docker.side_effect = [
            MagicMock(returncode=1, stdout=""),  # image inspect server1 (missing)
            MagicMock(returncode=0, stdout=""),  # pull server1
            MagicMock(returncode=0, stdout="container-id-1\n"),  # run server1
            inspect_response,  # inspect server1
            exec_response,  # exec -d server1
            MagicMock(returncode=1, stdout=""),  # image inspect server2 (missing)
            MagicMock(returncode=0, stdout=""),  # pull server2
            MagicMock(returncode=0, stdout="container-id-2\n"),  # run server2
            inspect_response,  # inspect server2
            exec_response,  # exec -d server2
        ]

        result = cli.compose_up(str(yaml_file), pull=True)

        assert result == 0
        assert mock_docker.call_count == 10

    def test_compose_up_no_pull(self, cli, mock_docker, tmp_path):
        """Test compose up with --no-pull."""
        yaml_file = tmp_path / "compose.yml"
        yaml_file.write_text("""
servers:
  server1: {}
""")

        exec_response = MagicMock(returncode=0, stdout="")
        inspect_response = MagicMock(returncode=0, stdout=json.dumps({
            "NetworkSettings": {
                "Ports": {
                    "8080/tcp": [{"HostPort": "32768"}],
                    "6080/tcp": [{"HostPort": "32769"}],
                }
            },
            "Config": {"Labels": {"mt5linux.managed": "true"}},
        }))
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout="container-id-1\n"),  # run only
            inspect_response,  # inspect server1
            exec_response,  # exec -d server1
        ]

        result = cli.compose_up(str(yaml_file), pull=False)

        assert result == 0
        assert mock_docker.call_count == 3

    def test_compose_up_skips_pull_when_image_exists_locally(self, cli, mock_docker, tmp_path):
        """Compose up should not pull an image that already exists locally."""
        yaml_file = tmp_path / "compose.yml"
        yaml_file.write_text("""
servers:
  server1: {}
""")

        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # image inspect (exists)
            MagicMock(returncode=0, stdout="container-id-1\n"),  # run
            MagicMock(returncode=0, stdout=json.dumps({
                "NetworkSettings": {"Ports": {}},
                "Config": {"Labels": {"mt5linux.managed": "true"}},
            })),  # inspect
            MagicMock(returncode=0, stdout=""),  # exec -d
        ]

        result = cli.compose_up(str(yaml_file), pull=True)

        assert result == 0
        docker_commands = [call.args[0] for call in mock_docker.call_args_list]
        assert ["image", "inspect", "lprett/mt5linux:latest"] in docker_commands
        assert ["pull", "lprett/mt5linux:latest"] not in docker_commands

    def test_compose_up_interpolates_env_file(
        self, cli, mock_docker, tmp_path, monkeypatch, capsys
    ):
        """Substitute explicit YAML references using the current directory's .env."""
        monkeypatch.chdir(tmp_path)
        Path("mt5linux.yml").write_text(
            "servers:\n  my_account_1:\n    mt5_password: ${PASSWORD_AC1}\n"
        )
        Path(".env").write_text("PASSWORD_AC1=secret-from-env\n")
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout="container-id\n"),  # run
            MagicMock(
                returncode=0,
                stdout=json.dumps(
                    {
                        "NetworkSettings": {"Ports": {}},
                        "Config": {"Labels": {"mt5linux.managed": "true"}},
                    }
                ),
            ),  # inspect
        ]

        result = cli.compose_up("mt5linux.yml", pull=False)

        assert result == 0
        run_args = mock_docker.call_args_list[0][0][0]
        assert "MT5_PASSWORD=secret-from-env" in run_args
        assert "secret-from-env" not in capsys.readouterr().out

    @pytest.mark.parametrize(
        ("server_config", "expected_ui_password"),
        [
            ("my_account: {}", "UI_PASSWORD="),
            ("my_account:\n    ui_password: null", "UI_PASSWORD="),
            (
                "my_account:\n    ui_password: ui-secret",
                "UI_PASSWORD=ui-secret",
            ),
        ],
        ids=["omitted", "null", "configured"],
    )
    def test_compose_ui_password_is_optional(
        self, cli, mock_docker, tmp_path, monkeypatch, server_config, expected_ui_password
    ):
        """Only set a noVNC password when one is configured."""
        import time

        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(time, "sleep", lambda _seconds: None)
        Path("mt5linux.yml").write_text(f"servers:\n  {server_config}\n")
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout="container-id\n"),  # run
            MagicMock(
                returncode=0,
                stdout=json.dumps(
                    {
                        "NetworkSettings": {"Ports": {}},
                        "Config": {"Labels": {"mt5linux.managed": "true"}},
                    }
                ),
            ),  # inspect
        ]

        assert cli.compose_up("mt5linux.yml", pull=False) == 0

        run_args = mock_docker.call_args_list[0][0][0]
        environment = [
            run_args[index + 1]
            for index, argument in enumerate(run_args[:-1])
            if argument == "-e"
        ]
        assert expected_ui_password in environment
        assert "UI_PASSWORD=None" not in environment

    def test_compose_down_happy_path(self, cli, mock_docker, tmp_path):
        """Test compose down happy path."""
        yaml_file = tmp_path / "compose.yml"
        yaml_file.write_text("""
servers:
  server1: {}
  server2: {}
""")

        # Each server: _is_managed (for stop), stop, _is_managed (for rm), rm = 4 calls per server
        # For 2 servers = 8 calls. Add extra for safety.
        def side_effect(*args, **kwargs):
            # Return managed=true for inspect calls, empty for others
            if args and "inspect" in args[0]:
                return MagicMock(returncode=0, stdout=json.dumps({"mt5linux.managed": "true"}))
            return MagicMock(returncode=0, stdout="")

        mock_docker.side_effect = side_effect

        result = cli.compose_down(str(yaml_file))

        assert result == 0

    def test_list_containers(self, cli, mock_docker):
        """Test list command output."""
        mock_docker.return_value = MagicMock(
            returncode=0,
            stdout="container-1|Up 5 minutes|0.0.0.0:32768->18812/tcp, 0.0.0.0:32769->6080/tcp|lprett/mt5linux:latest|mt5linux.managed=true,mt5linux.server-name=container-1\n"
                   "container-2|Exited|0.0.0.0:32770->18812/tcp|lprett/mt5linux:latest|mt5linux.managed=true,mt5linux.server-name=container-2\n"
        )

        result = cli.list_containers(all=False)

        assert result == 0

    def test_list_containers_all(self, cli, mock_docker):
        """Test list -a command."""
        mock_docker.return_value = MagicMock(
            returncode=0,
            stdout="container-1|Exited|0.0.0.0:32768->18812/tcp|lprett/mt5linux:latest|mt5linux.managed=true,mt5linux.server-name=container-1\n"
        )

        result = cli.list_containers(all=True)

        assert result == 0
        # Verify -a was passed
        call_args = mock_docker.call_args[0][0]
        assert "-a" in call_args

    def test_inspect_happy_path(self, cli, mock_docker):
        """Test inspect command."""
        mock_docker.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps({
                "State": {"Status": "running"},
                "Config": {
                    "Image": "lprett/mt5linux:latest",
                    "Labels": {"mt5linux.managed": "true", "mt5linux.search-on-init": "true"},
                    "Env": ["MT5_PASSWORD=secret", "UI_PASSWORD=ui-secret"]
                },
                "HostConfig": {"RestartPolicy": {"Name": "unless-stopped"}},
                "Created": "2024-01-01T00:00:00Z",
                "NetworkSettings": {
                    "Ports": {
                        "18812/tcp": [{"HostPort": "32768"}],
                        "6080/tcp": [{"HostPort": "32769"}],
                    }
                }
            })
        )

        result = cli.inspect("test-container")

        assert result == 0

    def test_inspect_not_found(self, cli, mock_docker):
        """Test inspect for non-existent container."""
        mock_docker.return_value = MagicMock(returncode=1, stderr="No such container")

        with pytest.raises(SystemExit) as exc:
            cli.inspect("nonexistent")
        assert exc.value.code != 0
        assert "not found" in str(exc.value)

    def test_inspect_not_managed(self, cli, mock_docker):
        """Test inspect for unmanaged container."""
        mock_docker.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps({
                "Config": {"Labels": {}, "Image": "nginx:latest"}
            })
        )

        with pytest.raises(SystemExit) as exc:
            cli.inspect("unmanaged")
        assert exc.value.code != 0
        assert "not a managed MT5 container" in str(exc.value)

    def test_start_stop_restart_lifecycle(self, cli, mock_docker):
        """Test start, stop, restart lifecycle commands."""
        # Mock _is_managed to return True
        with patch.object(cli, "_is_managed", return_value=True):
            # Start
            mock_docker.return_value = MagicMock(returncode=0, stdout="")
            result = cli.start("test")
            assert result == 0

            # Stop
            result = cli.stop("test")
            assert result == 0

            # Restart
            result = cli.restart("test")
            assert result == 0

    def test_logs_command(self, cli, mock_docker):
        """Test logs command."""
        with patch.object(cli, "_is_managed", return_value=True):
            mock_docker.return_value = MagicMock(returncode=0, stdout="log output\n")
            result = cli.logs("test", follow=False, tail=100)
            assert result == 0

            # Verify tail and follow args
            call_args = mock_docker.call_args[0][0]
            assert "--tail" in call_args
            assert "100" in call_args

    def test_logs_follow(self, cli, mock_docker):
        """Test logs -f command."""
        with patch.object(cli, "_is_managed", return_value=True):
            mock_docker.return_value = MagicMock(returncode=0, stdout="")
            result = cli.logs("test", follow=True, tail=50)
            assert result == 0

            call_args = mock_docker.call_args[0][0]
            assert "-f" in call_args

    def test_rm_command(self, cli, mock_docker):
        """Test rm command stops and removes."""
        with patch.object(cli, "_is_managed", return_value=True):
            mock_docker.side_effect = [
                MagicMock(returncode=0, stdout=""),  # stop
                MagicMock(returncode=0, stdout=""),  # rm
            ]
            result = cli.rm("test")
            assert result == 0
            assert mock_docker.call_count == 2

    def test_docker_not_available_error(self):
        """Test error when Docker is not available."""
        with patch("mt5linux._docker_ops._is_docker_available", return_value=False):
            with pytest.raises(SystemExit) as exc:
                DockerCLI()
            assert exc.value.code != 0
            assert "Docker CLI not found" in str(exc.value)

    def test_docker_daemon_unusable_error(self):
        """Test error when Docker daemon is unusable."""
        with (
            patch("mt5linux._docker_ops._is_docker_available", return_value=True),
            patch("subprocess.run", return_value=MagicMock(returncode=1, stderr="Cannot connect to daemon")),
        ):
            with pytest.raises(SystemExit) as exc:
                DockerCLI()
            assert exc.value.code != 0
            assert "Docker daemon is not accessible" in str(exc.value)


class TestFailurePaths:
    """Tests for documented failure paths."""

    @pytest.fixture
    def cli(self):
        with patch("mt5linux._docker_ops.check_docker", lambda: None):
            yield DockerCLI()

    @pytest.fixture
    def mock_docker(self, cli):
        with patch("mt5linux._docker_ops._run_docker") as mock:
            yield mock

    def test_duplicate_container_name(self, cli, mock_docker):
        """Test duplicate container name detection."""
        mock_docker.return_value = MagicMock(returncode=0, stdout="existing-name\n")

        with pytest.raises(SystemExit) as exc:
            cli.run(
                name="existing-name", tag="latest", rpyc_port=None, novnc_port=None,
                novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
                mt5_server=None, ui_password=None, host="0.0.0.0",
                pull=True
            )
        assert exc.value.code != 0
        assert "already exists" in str(exc.value)

    def test_invalid_yaml_file(self, cli, mock_docker, tmp_path):
        """Test invalid YAML file handling."""
        bad_file = tmp_path / "bad.yml"
        bad_file.write_text("servers: [invalid yaml")

        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0
        assert "Invalid YAML" in str(exc.value)

    def test_missing_composition_file(self, cli, mock_docker):
        """Test missing composition file handling."""
        with pytest.raises(SystemExit) as exc:
            cli.compose_up("nonexistent.yml", pull=False)
        assert exc.value.code != 0
        assert "not found" in str(exc.value)

    def test_missing_servers_section(self, cli, mock_docker, tmp_path):
        """Test missing servers section in YAML."""
        bad_file = tmp_path / "bad.yml"
        bad_file.write_text("other: value\n")

        with pytest.raises(SystemExit) as exc:
            cli.compose_up(str(bad_file), pull=False)
        assert exc.value.code != 0
        assert "Missing 'servers:' section" in str(exc.value)

    def test_missing_container_inspect(self, cli, mock_docker):
        """Test inspect missing container."""
        mock_docker.return_value = MagicMock(returncode=1, stderr="No such container")

        with pytest.raises(SystemExit) as exc:
            cli.inspect("missing")
        assert exc.value.code != 0
        assert "not found" in str(exc.value)

    def test_missing_container_lifecycle(self, cli, mock_docker):
        """Test lifecycle commands on missing container."""
        with patch.object(cli, "_is_managed", return_value=False):
            with pytest.raises(SystemExit) as exc:
                cli.start("missing")
            assert exc.value.code != 0
            assert "not a managed MT5 container" in str(exc.value)

    def test_unresolved_endpoint(self, cli, mock_docker):
        """Test container with no published ports."""
        mock_docker.side_effect = [
            MagicMock(returncode=0, stdout=""),  # ps -a check
            MagicMock(returncode=0, stdout=""),  # pull
            MagicMock(returncode=0, stdout="container-id\n"),  # run
            MagicMock(returncode=0, stdout=json.dumps({
                "Name": "/test",
                "NetworkSettings": {"Ports": {}},  # No ports!
                "Config": {"Labels": {"mt5linux.managed": "true"}},
            })),
        ]

        result = cli.run(
            name="test", tag="latest", rpyc_port=None, novnc_port=None,
            novnc_ws_port=None, vnc_port=None, mt5_login=None, mt5_password=None,
            mt5_server=None, ui_password=None, host="0.0.0.0",
            pull=True
        )

        assert result == 0
        # Should still succeed but report unknown ports


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
