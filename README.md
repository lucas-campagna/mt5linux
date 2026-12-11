# MetaTrader 5 for Linux

<!-- final pipeline test -->

A package that uses [Wine](https://www.winehq.org), [RPyC](https://github.com/tomerfiliba-org/rpyc), and [mt5server.exe](https://github.com/lucas-campagna/mt5linux/releases) (a standalone binary with all dependencies) to run [MetaTrader5](https://pypi.org/project/MetaTrader5) on Linux.

For an explanation of who should use mt5linux and why, see [Motivation and Use Cases](docs/MOTIVATION.md).

## Installation

1. Install [Wine](https://wiki.winehq.org/Download).

2. Install this package on **Linux** Python:

   ```bash
   pip install mt5linux
   ```

3. Download the latest [mt5server.exe](https://github.com/lucas-campagna/mt5linux/releases) release binary.

## Docker

### Linux Docker CLI

On Linux, install the CLI with YAML composition support and start a managed
container:

```bash
pip install "mt5linux[linux]"
mt5linux run
mt5linux list
```

The CLI assigns host ports automatically by default, so multiple containers can
run at once. For a multi-container example, see the root
[`mt5linux.yml`](mt5linux.yml) and the [Linux Docker CLI guide](docs/CLI.md).
`mt5linux compose up` and `mt5linux compose down` use `mt5linux.yml` in the
current directory by default; pass `-f/--file` to select another file.

### Direct Docker deployment

To manage the image directly with Docker or standard Docker Compose, see the
[Docker guide](docker/README.md). This is separate from the custom
`mt5linux compose` command and its `servers:` YAML format.

## Usage

### `.env` configuration

This section describes `.env` defaults for the Python `MetaTrader5(...)` API.
The Linux CLI's `compose` command has different behavior: it substitutes
explicit `${VARIABLE}` references in YAML values. See the
[CLI guide](docs/CLI.md#yaml-composition-and-env-files).

`MetaTrader5` reads unset constructor parameters from a `.env` file in the
current working directory. Keys are the parameter names in uppercase (for
example, `mt5_login` uses `MT5_LOGIN`). The `ui_host` parameter has been
removed; it now uses the `host` value. For backward compatibility, `UI_HOST`
in `.env` is mapped to `HOST` if `HOST` is not set.

Configuration precedence is:

1. A non-`None` value passed to `MetaTrader5(...)`
2. The matching value in `.env`
3. The built-in default, for parameters that have one

Constructor `mt5_login`, `mt5_password`, and `mt5_server` values are also used
as defaults for `mt5.initialize()`; values passed directly to `initialize()`
take precedence. With `search_on_init=True`, the configured server is searched
in the terminal before initialization when no `server` is passed to the call.

Built-in defaults are `host="localhost"`, `port=18812`, `timeout=300`,
`engine="auto"`, `image_tag="latest"`,
`search_on_init=True`, `materialized=True`, and `autostart=False`. The VNC host
port is auto-selected when starting a container. Unset
credentials and UI options without defaults remain `None`. See
[`.env.example`](.env.example) for the available keys.

### Option 1: Library-Managed Containers (Recommended for Docker)

By default, `MetaTrader5` attaches to an already-running server and does not
start a container. Set `autostart=True` to have the library start and manage a
Docker container:

```python
from mt5linux import MetaTrader5

# Using context manager (recommended for autostart=True)
with MetaTrader5(
    host="localhost",
    mt5_login=12345678,
    mt5_password="your_password",
    mt5_server="Broker-Server",
    engine="auto",        # 'auto', 'docker', or 'udocker'
    autostart=True,       # start a managed container (default: False)
    image_tag="latest",   # Docker image tag
    ui_port=8080,         # noVNC http port (auto-selected if None)
    ui_password=None,     # noVNC password
    # vnc_port=5901,      # Optional fixed host port; auto-selected by default
) as mt5:
    mt5.initialize()
    print(mt5.terminal_info())
    # Container is automatically stopped and removed on exit
```

Or without context manager (cleanup on `shutdown()`):

```python
from mt5linux import MetaTrader5

mt5 = MetaTrader5(
    host="localhost",
    mt5_login=12345678,
    mt5_password="your_password",
    mt5_server="Broker-Server",
    engine="auto",
    autostart=True,
)
mt5.initialize()
print(mt5.terminal_info())
mt5.shutdown()
# Container is automatically stopped and removed on shutdown()
```

### Option 2: Manual Docker

Start the standard Docker Compose configuration from the project root:

```bash
docker compose -f docker/docker-compose.yml up -d
```

Then connect:

```python
from mt5linux import MetaTrader5

mt5 = MetaTrader5(host="localhost", port=18812)
mt5.initialize()
mt5.terminal_info()
mt5.shutdown()
```

### Option 3: Standalone Server (Linux with Wine)

1. Open MetaTrader5 on Windows/Wine.

2. Start the server:

   ```bash
   wine mt5server.exe [-p/--port <port>]
   ```

   The default port is `18812`. View all options with:
   ```bash
   wine mt5server.exe --help
   ```

3. Connect from Linux Python:

   ```python
   from mt5linux import MetaTrader5

   mt5 = MetaTrader5()
   mt5.initialize(server=<server_ip>, login=<login_id>, password=<password>)
   # Or simply: mt5.initialize() to auto-search for the server
   mt5.terminal_info()
   mt5.shutdown()
   ```

### Accessing Container Properties

When using library-managed containers, access the container manager via the `container` property:

```python
mt5 = MetaTrader5(
    mt5_login=12345678,
    mt5_password="password",
    autostart=True,
)

print(mt5.container.name)        # Container name
print(mt5.container.status())   # 'running', 'exited', etc.
print(mt5.container.ui_port)     # noVNC port
print(mt5.container.vnc_port)    # Published VNC/WebSocket host port
print(mt5.container.is_running())  # True/False

mt5.container.stop()   # Stop container
mt5.container.start()  # Start container (if using controlled containers)
mt5.container.remove() # Remove container
```

For the mt5linux Docker container, `algo_trading` reads the terminal's current
Algo Trading state and can enable or disable it:

```python
if not mt5.initialize():
    raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")

print(mt5.container.algo_trading)  # True if enabled, False if disabled
mt5.container.algo_trading = False
mt5.container.algo_trading = True
```

Changing the state sends Ctrl+E to the MT5 terminal only when needed, then
confirms the requested state. This control is available for Docker containers,
not standalone MT5 servers, and requires an initialized terminal.

For full API documentation, see the [official MetaTrader5 Python integration](https://www.mql5.com/en/docs/integration/python_metatrader5/).

## Container Lifecycle Notes

- **`autostart=False`** (default): Container is managed externally (e.g., via `mt5linux compose up` or `mt5linux run`). The library does not stop/remove it on `shutdown()` or context exit.
- **`autostart=True`**: Container is created and owned by the library. It is **stopped and removed** when:
  - The context manager exits (`with MetaTrader5(...) as mt5:`)
  - `mt5.shutdown()` is called
  - The `MetaTrader5` instance is garbage collected (`__del__`)

The `ui_host` parameter has been removed; the `host` value is used for UI binding. For backward compatibility, the `UI_HOST` environment variable maps to `HOST` if `HOST` is not set.

## CLI autocomplete (optional)

`mt5linux` supports shell autocomplete for commands and managed container names
via `argcomplete`.

```bash
pip install "mt5linux[linux,autocomplete]"
activate-global-python-argcomplete --user
```

Restart your shell after activation. For shell-specific/manual setup and details
on the completed commands, see the [CLI guide](docs/CLI.md#shell-autocomplete).

## Thanks

- [hpdeandrade](https://github.com/hpdeandrade) for many improvements and insights about [docker](https://github.com/ananta-dev).
- [ananta-dev](https://github.com/ananta-dev) for project [motivation](https://github.com/lucas-campagna/mt5linux/blob/master/docs/MOTIVATION.md#motivation-and-use-cases).
