from unittest.mock import Mock

from mt5linux.ui import UI


def test_search_server_waits_for_container_search_acknowledgement():
    connection = Mock()

    UI(connection).search_server("Broker-Demo")

    code = connection.execute.call_args.args[0]
    compile(code, "<UI.search_server>", "exec")
    assert "C:\\\\server" in code
    assert "C:\\\\server_search_done\\\\" in code
    assert "'Broker-Demo'" in code
    assert "_mt5linux_result_dir" in code
    assert "if not _mt5linux_os.path.isdir" in code
    assert "time.monotonic()" in code
    assert "Timed out waiting for MT5 server search to complete" in code
