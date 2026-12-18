# MetaTrader 5 for Linux

`mt5linux` connects the official [MetaTrader5 Python API](https://pypi.org/project/MetaTrader5/) to MetaTrader 5 running on Linux through Wine and RPyC.

For background, see [Motivation and Use Cases](docs/MOTIVATION.md).

## Quick start

Install the Python package:

```bash
pip install mt5linux
```

Start a managed container and connect:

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

`autostart=True` requires Docker or udocker. The container is stopped and removed when the context exits. To connect to an existing server instead, leave `autostart` disabled and configure its `host` and `port`.

## Choose how to run MT5

| Setup | Instructions |
| --- | --- |
| Python API | `pip install mt5linux` |
| Linux CLI | `pip install "mt5linux[linux]"` — see the [CLI guide](docs/CLI.md) |
| Homebrew or Linux binary | See [CLI installation](docs/CLI.md#install) |
| Direct Docker | See the [Docker guide](docker/README.md) |
| Standalone Wine server | See [connecting to an existing server](docs/PYTHON_API.md#connect-to-an-existing-server) |

## Configuration

The Python API can read constructor defaults from a `.env` file in the current directory; values passed to `MetaTrader5(...)` take precedence. See [`.env.example`](.env.example) and the [Python API guide](docs/PYTHON_API.md).

## More documentation

- [Python API](docs/PYTHON_API.md) — configuration, lifecycle, and container controls
- [Linux CLI](docs/CLI.md) — managed containers, Compose, and autocomplete
- [Direct Docker](docker/README.md) — Docker deployment and configuration
- [Official MetaTrader5 Python integration](https://www.mql5.com/en/docs/integration/python_metatrader5/)

Release artifacts include SLSA Level 3 provenance, SBOMs, and Cosign signatures. See the [verification instructions](docs/CLI.md#supply-chain-verification-optional).

## Thanks

Thanks to [hpdeandrade](https://github.com/hpdeandrade) for Docker improvements and [ananta-dev](https://github.com/ananta-dev) for project motivation.
