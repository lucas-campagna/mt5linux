from unittest.mock import MagicMock, call

import pytest

import mt5linux._container_manager as container_manager_module
from mt5linux._container_manager import ContainerManager
from mt5linux.ui import UI

TERMINAL_TRADE_ALLOWED = (
    "getattr(mt5.terminal_info(), 'trade_allowed', None)"
)


def make_container_manager():
    manager = object.__new__(ContainerManager)
    manager.eval = MagicMock()
    manager._ui = MagicMock(spec=UI)
    return manager


def test_algo_trading_getter_returns_terminal_state():
    manager = make_container_manager()
    manager.eval.return_value = True

    assert manager.algo_trading is True
    manager.eval.assert_called_once_with(TERMINAL_TRADE_ALLOWED)

    manager.eval.return_value = False
    assert manager.algo_trading is False


def test_algo_trading_getter_raises_when_terminal_state_is_unavailable():
    manager = make_container_manager()
    manager.eval.return_value = None

    with pytest.raises(RuntimeError, match="initialize"):
        _ = manager.algo_trading


def test_algo_trading_setter_does_not_toggle_if_state_already_matches():
    manager = make_container_manager()
    manager.eval.return_value = True

    manager.algo_trading = True

    manager.eval.assert_called_once_with(TERMINAL_TRADE_ALLOWED)
    manager._ui.toggle_algo_trading.assert_not_called()


def test_algo_trading_setter_toggles_and_waits_for_requested_state():
    manager = make_container_manager()
    manager.eval.side_effect = [False, True]

    manager.algo_trading = True

    manager.eval.assert_has_calls(
        [call(TERMINAL_TRADE_ALLOWED), call(TERMINAL_TRADE_ALLOWED)]
    )
    manager._ui.toggle_algo_trading.assert_called_once_with()


def test_algo_trading_setter_rejects_non_boolean_values():
    manager = make_container_manager()

    with pytest.raises(TypeError, match="bool"):
        manager.algo_trading = 1

    manager.eval.assert_not_called()
    manager._ui.toggle_algo_trading.assert_not_called()


def test_algo_trading_setter_times_out_if_hotkey_does_not_change_state(
    monkeypatch,
):
    manager = make_container_manager()
    manager.eval.return_value = False
    monotonic_values = iter([0.0, 6.0])
    monkeypatch.setattr(
        container_manager_module.time,
        "monotonic",
        lambda: next(monotonic_values),
    )

    with pytest.raises(TimeoutError, match="did not become enabled"):
        manager.algo_trading = True

    manager._ui.toggle_algo_trading.assert_called_once_with()


def test_ui_toggle_sends_command_to_docker_control_pipe():
    connection = MagicMock()
    ui = UI(connection)

    ui.toggle_algo_trading()

    code = connection.execute.call_args.args[0]
    assert "C:\\algo_trading" in code
    assert "os.path.exists" in code
    assert "pipe.write('toggle')" in code
    assert "Recreate the container" in code
    assert "updated lprett/mt5linux image" in code


def test_ui_toggle_raises_clear_error_for_outdated_container():
    connection = MagicMock()
    connection.execute.side_effect = RuntimeError(
        "Algo Trading hotkey control is only available in Docker containers"
    )
    ui = UI(connection)

    with pytest.raises(RuntimeError, match=r"Recreate the container.*updated lprett/mt5linux image"):
        ui.toggle_algo_trading()
