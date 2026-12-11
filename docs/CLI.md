# Linux Docker CLI

The `mt5linux` command manages MT5 Docker containers on Linux. It requires the
Docker CLI and an accessible Docker daemon. Its `compose` command uses
mt5linux's own `servers:` YAML format; it is not standard Docker Compose.
`python -m mt5linux` can be used instead of the `mt5linux` command.

## Install

Install the Linux extra to include the YAML parser required by `compose`:

```bash
pip install "mt5linux[linux]"
mt5linux --help
```

## Create a container

```bash
mt5linux run
```

This creates a managed container with a Docker-generated name. If the selected
`lprett/mt5linux:<tag>` image is not available locally, mt5linux pulls it first.
Host ports are assigned automatically so multiple containers can run concurrently.
Use `mt5linux run --help` for all options.

Common options:

| Option | Purpose | Default |
| --- | --- | --- |
| `--name` | Set the Docker container name | Docker-generated |
| `--tag` | Select a tag from `lprett/mt5linux` | `latest` |
| `--rpyc-port` | Set the host RPyC port | Auto-assigned |
| `--novnc-port` | Set the host noVNC HTTP port | Auto-assigned |
| `--novnc-ws-port` | Set the host noVNC WebSocket port | Auto-assigned |
| `--vnc-port` | Set the host VNC port | Auto-assigned |
| `--mt5-login`, `--mt5-password`, `--mt5-server` | Configure MT5 auto-login | Unset |
| `--ui-password` | Set the noVNC password | Unset |
| `--host` | Host for RPyC and UI/WebSocket binding | `0.0.0.0` |
| `--no-pull` | Do not pull the image, even if it is missing locally | Pull only when missing locally |

The image repository is fixed; choose an image version with `--tag`, not an
arbitrary image name. When all three MT5 credentials are provided, server search
on initialization is enabled automatically.

## YAML composition and `.env` files

The project root contains a reference configuration:

```bash
mt5linux compose up
mt5linux compose down
```

Without `-f/--file`, both commands use `mt5linux.yml` in the current working
directory. To select a different file, use `mt5linux compose up -f other.yml`
or `mt5linux compose down --file other.yml`. `compose up` pulls an image only
when its selected tag is missing locally; add `--no-pull` to skip pulling.

Each key under `servers:` becomes a container name. Create a local `.env` file
in the **current working directory**, keep it out of version control, and
reference its variables explicitly in YAML values:

```dotenv
MT5_LOGIN_AC1=your-login
PASSWORD_AC1=your-password
MT5_SERVER_AC1=your-broker-server
```

```yaml
servers:
  my_account_1:
    mt5_login: ${MT5_LOGIN_AC1}
    mt5_password: ${PASSWORD_AC1}
    mt5_server: ${MT5_SERVER_AC1}
```

The root [`mt5linux.yml`](../mt5linux.yml) demonstrates two accounts, dynamic
ports, image tags, and optional UI settings. Copy it and replace the example
values in `.env` before running it.

`.env` values are substituted only when referenced as `${VARIABLE}` in the
YAML. They are **not** automatically mapped to fields by name. Literal YAML
values take effect as written; omitted fields use their documented defaults.
A referenced variable that is missing from `.env` is an error. For example,
`mt5_password` is the YAML field and `PASSWORD_AC1` is the variable name in
`.env`.

The Python `MetaTrader5(...)` API has separate `.env` behavior: it reads
uppercase constructor names as defaults. See the [README `.env` section](../README.md#env-configuration)
for that API behavior.

### Composition fields

The supported per-server fields are:

| YAML field | Purpose | Default |
| --- | --- | --- |
| `tag` | Image tag from `lprett/mt5linux` | `latest` |
| `mt5_login`, `mt5_password`, `mt5_server` | MT5 account credentials | Unset |
| `rpyc_port` | Host port mapped to container RPyC port `18812` | Auto-assigned |
| `novnc_port` | Host port mapped to noVNC HTTP port `8080` | Auto-assigned |
| `novnc_ws_port` | Host port mapped to noVNC WebSocket port `6080` | Auto-assigned |
| `vnc_port` | Host port mapped to VNC port `5901` | Auto-assigned |
| `host` | Host for RPyC and UI/WebSocket binding | `0.0.0.0` |
| `ui_password` | noVNC UI password | Unset |

The four port options configure **host** ports; omit them to let Docker assign
available ports. `search_on_init` is derived automatically from the three MT5
credentials and is not a YAML field. Omit `ui_password` or set it to `null` to
leave the UI unprotected; a non-empty value enables the password.

## List and manage containers

```bash
mt5linux list
mt5linux list --all                 # Include stopped containers
mt5linux inspect my_account_1
mt5linux inspect --all
mt5linux stop my_account_1 my_account_2
mt5linux start my_account_1
mt5linux restart my_account_1
mt5linux logs --follow my_account_1
mt5linux rm my_account_1
```

`start`, `stop`, `restart`, and `rm` accept multiple container names or
`--all`. `start --all` includes stopped containers; `stop --all` and
`restart --all` operate on running containers; `rm --all` includes stopped and
running managed containers. `inspect --all` inspects all managed containers.
`logs` accepts one name; use `-n/--tail` to choose how many lines to show
(default: 100).

`stop` keeps a container so it can be started later. `rm` and `compose down`
remove containers. Use `mt5linux --help` or a command's `--help` for details.

To connect through the Python API by managed container name:

```python
from mt5linux import MetaTrader5

mt5 = MetaTrader5(host="my_account_1")
```

## Python API changes

The Python `MetaTrader5` class has been updated with the following changes:

- **Removed `ui_host` parameter**: The `host` value is now used for both RPyC and UI binding.
- **Context manager support**: Use `with MetaTrader5(...) as mt5:` for automatic container cleanup.
- **Automatic container cleanup**: When `autostart=True`, the container is stopped and removed on:
  - Context manager exit (`with MetaTrader5(...) as mt5:`)
  - `mt5.shutdown()` call
  - Object destruction (`__del__`)

For containers managed by the CLI (`mt5linux run` / `mt5linux compose up`), the library does not stop or remove them on shutdown (use the CLI for that).

For backward compatibility, the `UI_HOST` environment variable maps to `HOST` if `HOST` is not set in `.env` files.

## Shell autocomplete

Install the optional completion dependency and enable argcomplete:

```bash
pip install "mt5linux[linux,autocomplete]"
activate-global-python-argcomplete --user
```

Restart your shell after activation. Completion covers commands and managed
container names; it queries Docker for the current containers. For shell-specific
setup, see the [argcomplete documentation](https://kislyuk.github.io/argcomplete/).
