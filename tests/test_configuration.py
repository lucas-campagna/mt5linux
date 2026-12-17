import inspect
from unittest.mock import MagicMock

import pytest

import mt5linux.metatrader5 as metatrader5_module
from mt5linux import MetaTrader5


@pytest.fixture(autouse=True)
def isolate_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def mocked_container_manager(monkeypatch):
    container = MagicMock()
    factory = MagicMock(return_value=container)
    monkeypatch.setattr(metatrader5_module, "ContainerManager", factory)
    return factory


def test_all_constructor_parameters_default_to_none():
    parameters = inspect.signature(MetaTrader5.__init__).parameters

    assert all(
        parameter.default is None
        for name, parameter in parameters.items()
        if name != "self"
    )


def test_builtin_defaults_are_used_without_env_file(mocked_container_manager):
    client = MetaTrader5()

    mocked_container_manager.assert_called_once_with(
        engine="auto",
        host="localhost",
        port=18812,
        timeout=300,
        image_tag="latest",
        mt5_login=None,
        mt5_password=None,
        mt5_server=None,
        ui_port=None,
        ui_password=None,
        ui_host="localhost",  # Now derived from host
        vnc_port=None,
        materialized=True,
        autostart=False,
    )
    assert client._search_on_init is True
    assert client._materialized is True
    assert client.autostart is False


def test_env_values_fill_unset_parameters(tmp_path, mocked_container_manager):
    (tmp_path / ".env").write_text(
        """\
HOST=env-host
PORT=18820
TIMEOUT=120
ENGINE=udocker
IMAGE_TAG=custom
MT5_LOGIN=10001
MT5_PASSWORD=secret
MT5_SERVER=demo-server
UI_PORT=6080
UI_PASSWORD=ui-secret
VNC_PORT=5902
SEARCH_ON_INIT=no
MATERIALIZED=0
AUTOSTART=yes
""",
        encoding="utf-8",
    )

    client = MetaTrader5()

    mocked_container_manager.assert_called_once_with(
        engine="udocker",
        host="env-host",
        port=18820,
        timeout=120,
        image_tag="custom",
        mt5_login="10001",
        mt5_password="secret",
        mt5_server="demo-server",
        ui_port=6080,
        ui_password="ui-secret",
        ui_host="env-host",  # Derived from HOST
        vnc_port=5902,
        materialized=False,
        autostart=True,
    )
    assert client._search_on_init is False
    assert client._materialized is False
    assert client.autostart is True

    client.initialize()
    manager = mocked_container_manager.return_value
    manager.ui.search_server.assert_not_called()
    initialize_code = manager.eval.call_args.args[0]
    assert "'login': 10001" in initialize_code
    assert "'password': 'secret'" in initialize_code
    assert "'server': 'demo-server'" in initialize_code


def test_ui_host_env_is_not_a_host_alias(tmp_path, mocked_container_manager):
    (tmp_path / ".env").write_text("UI_HOST=legacy-host\n", encoding="utf-8")

    MetaTrader5()

    assert mocked_container_manager.call_args.kwargs["host"] == "localhost"


def test_code_values_override_env_values(
    tmp_path, mocked_container_manager
):
    (tmp_path / ".env").write_text(
        """\
HOST=env-host
PORT=18820
MT5_SERVER=env-server
SEARCH_ON_INIT=true
MATERIALIZED=true
AUTOSTART=true
""",
        encoding="utf-8",
    )

    client = MetaTrader5(
        host="code-host",
        port=0,
        mt5_server="",
        search_on_init=False,
        materialized=False,
        autostart=False,
    )

    values = mocked_container_manager.call_args.kwargs
    assert values["host"] == "code-host"
    assert values["port"] == 0
    assert values["mt5_server"] == ""
    assert values["materialized"] is False
    assert values["autostart"] is False
    assert client._search_on_init is False


def test_initialize_uses_constructor_credentials_and_searches_server(
    mocked_container_manager,
):
    client = MetaTrader5(
        mt5_login=1192081018,
        mt5_password="secret",
        mt5_server="Broker-Demo",
        search_on_init=True,
    )
    manager = mocked_container_manager.return_value

    client.initialize()

    manager.ui.search_server.assert_called_once_with("Broker-Demo")
    initialize_code = manager.eval.call_args.args[0]
    assert "'login': 1192081018" in initialize_code
    assert "'password': 'secret'" in initialize_code
    assert "'server': 'Broker-Demo'" in initialize_code


def test_initialize_arguments_override_constructor_credentials(
    mocked_container_manager,
):
    client = MetaTrader5(
        mt5_login=123,
        mt5_password="constructor-password",
        mt5_server="Constructor-Server",
        search_on_init=True,
    )
    manager = mocked_container_manager.return_value

    client.initialize(
        login=456,
        password="call-password",
        server="Call-Server",
    )

    manager.ui.search_server.assert_called_once_with("Call-Server")
    initialize_code = manager.eval.call_args.args[0]
    assert "'login': 456" in initialize_code
    assert "'password': 'call-password'" in initialize_code
    assert "'server': 'Call-Server'" in initialize_code


def test_initialize_propagates_server_search_failure(mocked_container_manager):
    client = MetaTrader5(mt5_server="Broker-Demo", search_on_init=True)
    manager = mocked_container_manager.return_value
    manager.ui.search_server.side_effect = RuntimeError("search failed")

    with pytest.raises(RuntimeError, match="search failed"):
        client.initialize()

    manager.eval.assert_not_called()


@pytest.mark.parametrize(
    ("key", "value", "expected_message"),
    [
        ("PORT", "not-an-int", "PORT"),
        ("AUTOSTART", "maybe", "AUTOSTART"),
    ],
)
def test_invalid_typed_env_values_raise_clear_errors(
    tmp_path, mocked_container_manager, key, value, expected_message
):
    (tmp_path / ".env").write_text(f"{key}={value}\n", encoding="utf-8")

    with pytest.raises(ValueError, match=expected_message):
        MetaTrader5()

    mocked_container_manager.assert_not_called()
