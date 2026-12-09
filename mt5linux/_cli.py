"""Linux Docker CLI for MetaTrader 5 containers."""

from __future__ import annotations

import argparse
import sys

try:
    import yaml
except ImportError:
    yaml = None

try:
    import argcomplete
except ImportError:  # pragma: no cover - optional dependency
    argcomplete = None

from mt5linux._docker_cli import DockerCLI


def _check_yaml_available() -> None:
    """Check if PyYAML is available for YAML commands."""
    if yaml is None:
        sys.exit(
            "Error: PyYAML is required for YAML commands. "
            "Install with: pip install 'mt5linux[linux]'"
        )


def _container_name_completer(
    prefix: str, parsed_args: argparse.Namespace, **kwargs
) -> list[str]:
    """Argcomplete completer for managed container names."""
    # Include stopped containers so completion works for start/rm/logs/inspect too.
    try:
        cli = DockerCLI(check_docker=False)
        names = cli.managed_container_names(all_containers=True)
    except OSError:
        return []
    return [name for name in names if name.startswith(prefix)]


def _create_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="mt5linux",
        description="Linux Docker CLI for MetaTrader 5 containers",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.1.1",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    # run command
    run_parser = subparsers.add_parser(
        "run", help="Create and start a managed MT5 container"
    )
    run_parser.add_argument(
        "--name", help="Container name (default: Docker-generated name)"
    )
    run_parser.add_argument(
        "--tag", default="latest", help="Image tag for lprett/mt5linux (default: latest)"
    )
    run_parser.add_argument(
        "--rpyc-port", type=int, help="Host RPyC port (default: auto-assigned)"
    )
    run_parser.add_argument(
        "--novnc-port", type=int, help="Host noVNC HTTP page port (default: auto-assigned)"
    )
    run_parser.add_argument(
        "--novnc-ws-port", type=int, help="Host noVNC WebSocket proxy port (default: auto-assigned)"
    )
    run_parser.add_argument(
        "--vnc-port", type=int, default=None, help="Host VNC port (default: auto-assigned)"
    )
    run_parser.add_argument(
        "--mt5-login", help="MT5 account login"
    )
    run_parser.add_argument(
        "--mt5-password", help="MT5 account password"
    )
    run_parser.add_argument(
        "--mt5-server", help="MT5 trade server"
    )
    run_parser.add_argument(
        "--ui-password", help="UI (noVNC) password"
    )
    run_parser.add_argument(
        "--host", default="0.0.0.0", help="Host/interface for UI and WebSocket (default: 0.0.0.0)"
    )
    run_parser.add_argument(
        "--no-pull", action="store_true", help="Skip pulling the image"
    )

    # compose up command
    compose_up_parser = subparsers.add_parser(
        "compose", help="Manage multi-server YAML compositions"
    )
    compose_subparsers = compose_up_parser.add_subparsers(
        dest="compose_command", metavar="SUBCOMMAND"
    )

    up_parser = compose_subparsers.add_parser(
        "up", help="Create and start servers from YAML"
    )
    up_parser.add_argument(
        "-f",
        "--file",
        default="mt5linux.yml",
        help="Path to YAML composition file (default: mt5linux.yml)",
    )
    up_parser.add_argument(
        "--no-pull", action="store_true", help="Skip pulling images"
    )

    down_parser = compose_subparsers.add_parser(
        "down", help="Stop and remove servers from YAML"
    )
    down_parser.add_argument(
        "-f",
        "--file",
        default="mt5linux.yml",
        help="Path to YAML composition file (default: mt5linux.yml)",
    )

    # list command
    list_parser = subparsers.add_parser(
        "list", help="List managed MT5 containers"
    )
    list_parser.add_argument(
        "-a", "--all", action="store_true", help="Show all containers (including stopped)"
    )

    # inspect command
    inspect_parser = subparsers.add_parser(
        "inspect", help="Inspect managed MT5 container(s)"
    )
    inspect_names = inspect_parser.add_argument(
        "names", nargs="*", help="Container name(s)"
    )
    inspect_names.completer = _container_name_completer
    inspect_parser.add_argument(
        "-a", "--all", action="store_true", help="Inspect all managed containers"
    )

    # Lifecycle commands
    for cmd_name, cmd_help in [
        ("start", "Start stopped managed container(s)"),
        ("stop", "Stop running managed container(s)"),
        ("restart", "Restart managed container(s)"),
        ("logs", "Show logs from a managed container"),
        ("rm", "Remove managed container(s)"),
    ]:
        cmd_parser = subparsers.add_parser(cmd_name, help=cmd_help)
        if cmd_name == "logs":
            name_argument = cmd_parser.add_argument("name", help="Container name")
            name_argument.completer = _container_name_completer
            cmd_parser.add_argument(
                "-f", "--follow", action="store_true", help="Follow log output"
            )
            cmd_parser.add_argument(
                "-n", "--tail", type=int, default=100, help="Number of lines to show"
            )
        else:
            names_argument = cmd_parser.add_argument(
                "names", nargs="*", help="Container name(s)"
            )
            names_argument.completer = _container_name_completer
            cmd_parser.add_argument(
                "-a", "--all", action="store_true", help="Apply to all managed containers"
            )

    return parser


def main() -> int:
    """Main CLI entry point."""
    parser = _create_parser()
    if argcomplete is not None:
        argcomplete.autocomplete(parser)
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    cli = DockerCLI()

    try:
        if args.command == "run":
            return cli.run(
                name=args.name,
                tag=args.tag,
                rpyc_port=args.rpyc_port,
                novnc_port=args.novnc_port,
                novnc_ws_port=args.novnc_ws_port,
                vnc_port=args.vnc_port,
                mt5_login=args.mt5_login,
                mt5_password=args.mt5_password,
                mt5_server=args.mt5_server,
                ui_password=args.ui_password,
                host=args.host,
                pull=not args.no_pull,
            )

        elif args.command == "compose":
            _check_yaml_available()
            if args.compose_command == "up":
                return cli.compose_up(args.file, pull=not args.no_pull)
            elif args.compose_command == "down":
                return cli.compose_down(args.file)
            else:
                parser.print_help()
                return 1

        elif args.command == "list":
            return cli.list_containers(all=args.all)

        elif args.command == "inspect":
            names = list(args.names)
            if args.all:
                names = cli.managed_container_names(all_containers=True)
            if not names:
                print("Error: provide container name(s) or --all", file=sys.stderr)
                return 1
            for i, name in enumerate(names):
                if i:
                    print()
                result = cli.inspect(name)
                if result != 0:
                    return result
            return 0

        elif args.command in ("start", "stop", "restart", "logs", "rm"):
            method = getattr(cli, args.command)
            if args.command == "logs":
                return method(args.name, follow=args.follow, tail=args.tail)
            names = list(args.names)
            if args.all:
                include_all = args.command in ("rm",)
                names = cli.managed_container_names(all_containers=include_all)
                # For start --all, include stopped containers too.
                if args.command == "start":
                    names = cli.managed_container_names(all_containers=True)
            if not names:
                print("Error: provide container name(s) or --all", file=sys.stderr)
                return 1
            for name in names:
                result = method(name)
                if result != 0:
                    return result
            return 0

        else:
            parser.print_help()
            return 1

    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        return 130
    except SystemExit:
        raise
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
