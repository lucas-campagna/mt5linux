# Python API

`mt5linux.MetaTrader5` connects Python to a MetaTrader 5 terminal through the
RPyC server. The library can attach to an existing server or start a managed
container. For the official API reference, see the
[MetaTrader5 Python integration](https://www.mql5.com/en/docs/integration/python_metatrader5/).

## Quick start

Install the package:

```bash
pip install mt5linux
```

To start and manage a container from Python, set `autostart=True`:

```python
from mt5linux import MetaTrader5

with MetaTrader5(
    mt5_login=12345678,
    mt5_password="your_password",
    mt5_server="Broker-Server",
    autostart=True,
) as mt5:
    if not mt5.initialize():
        raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")

    print(mt5.terminal_info())
```

The default `engine="auto"` uses Docker when available and can fall back to
udocker. The context manager stops and removes the library-managed container
when it exits.

By default, `autostart=False`: the client attaches to an already-running
server. Set `host` and `port` if it is not listening at `localhost:18812`.

## Configuration and `.env`

`MetaTrader5` reads unset constructor parameters from a `.env` file in the
current working directory. Keys are parameter names in uppercase (for example,
`mt5_login` uses `MT5_LOGIN`). Explicit non-`None` constructor arguments take
precedence over `.env` values, which take precedence over built-in defaults.
See [`.env.example`](../.env.example) for the available settings.

`HOST` is used for both the RPyC connection and the noVNC UI address. The
constructor's `mt5_login`, `mt5_password`, and `mt5_server` values are also
defaults for `mt5.initialize()`; values passed directly to `initialize()`
take precedence. With `search_on_init=True`, the configured server is searched
in the terminal when `initialize()` is called without a `server` argument.

| Parameter | Default |
| --- | --- |
| `host` | `"localhost"` |
| `port` | `18812` |
| `timeout` | `300` |
| `engine` | `"auto"` |
| `image_tag` | `"latest"` |
| `search_on_init` | `True` |
| `materialized` | `True` |
| `autostart` | `False` |
| `ui_port`, `vnc_port` | Auto-selected when starting a container |
| Credentials and UI options without defaults | `None` |

The Linux CLI's `compose` command has separate `.env` behavior: it substitutes
explicit `${VARIABLE}` references in YAML values. See the
[CLI guide](CLI.md#yaml-composition-and-env-files).

## Container lifecycle

- With `autostart=False` (the default), the container or server is managed
  externally. `shutdown()` and context-manager exit do not stop or remove it.
- With `autostart=True`, the library owns the container and stops and removes it
  when the context manager exits, `shutdown()` is called, or the instance is
  garbage-collected.

For server setup options, see the [Linux CLI guide](CLI.md) or
[Docker guide](../docker/README.md).

## Connect to an existing server

### Docker

Start the standard Docker Compose configuration:

```bash
docker compose -f docker/docker-compose.yml up -d
```

Then connect from Python:

```python
from mt5linux import MetaTrader5

mt5 = MetaTrader5(host="localhost", port=18812)
if not mt5.initialize():
    raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")

print(mt5.terminal_info())
mt5.shutdown()
```

### Standalone server with Wine

Open MetaTrader 5 on Windows or in Wine, then start the server:

```bash
wine mt5server.exe [-p/--port <port>]
```

The default port is `18812`. Run `wine mt5server.exe --help` to see all
options. From Linux, connect to the host running Wine and initialize the
terminal:

```python
from mt5linux import MetaTrader5

mt5 = MetaTrader5(host="server-ip", port=18812)
mt5.initialize(
    server="Broker-Server",
    login=12345678,
    password="your_password",
)
print(mt5.terminal_info())
mt5.shutdown()
```

## Managed-container controls

For a library-managed container, the `container` property exposes its manager:

```python
print(mt5.container.name)
print(mt5.container.status())
print(mt5.container.ui_port)
print(mt5.container.vnc_port)
print(mt5.container.is_running())

mt5.container.stop()
mt5.container.start()
mt5.container.remove()
```

For Docker containers, `mt5.container.algo_trading` reads and can change the
terminal's Algo Trading state:

```python
print(mt5.container.algo_trading)
mt5.container.algo_trading = False
mt5.container.algo_trading = True
```

Changing the state sends Ctrl+E only when needed, then confirms the requested
state. This control is available for Docker containers, not standalone
servers, and requires an initialized terminal.
