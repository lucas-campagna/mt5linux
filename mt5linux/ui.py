import logging
import time
import uuid


class UI:
    def __init__(self, conn):
        self.__conn = conn

    def search_server(self, server):
        if not server:
            logging.error("Server not provided")
            return

        request_id = uuid.uuid4().hex
        request_path = r"C:\server"
        result_path = rf"C:\server_search_done\{request_id}"
        code = (
            "import os as _mt5linux_os\n"
            "import time as _mt5linux_time\n"
            f"_mt5linux_request_id = {request_id!r}\n"
            f"_mt5linux_server = {str(server)!r}\n"
            f"_mt5linux_request_path = {request_path!r}\n"
            f"_mt5linux_result_dir = {r'C:\\server_search_done'!r}\n"
            f"_mt5linux_result_path = {result_path!r}\n"
            "if not _mt5linux_os.path.isdir(_mt5linux_result_dir):\n"
            "    with open(_mt5linux_request_path, 'w') as _mt5linux_pipe:\n"
            "        _mt5linux_pipe.write(_mt5linux_server)\n"
            "    _mt5linux_time.sleep(1)\n"
            "else:\n"
            "    try:\n"
            "        _mt5linux_os.remove(_mt5linux_result_path)\n"
            "    except FileNotFoundError:\n"
            "        pass\n"
            "    with open(_mt5linux_request_path, 'w') as _mt5linux_pipe:\n"
            "        _mt5linux_pipe.write(\n"
            "            _mt5linux_request_id + '\\t' + _mt5linux_server + '\\n'\n"
            "        )\n"
            "    _mt5linux_deadline = _mt5linux_time.monotonic() + 60\n"
            "    while not _mt5linux_os.path.exists(_mt5linux_result_path):\n"
            "        if _mt5linux_time.monotonic() >= _mt5linux_deadline:\n"
            "            raise TimeoutError(\n"
            "                'Timed out waiting for MT5 server search to complete'\n"
            "            )\n"
            "        _mt5linux_time.sleep(0.1)\n"
            "    with open(_mt5linux_result_path) as _mt5linux_result:\n"
            "        _mt5linux_status = _mt5linux_result.read().strip()\n"
            "    _mt5linux_os.remove(_mt5linux_result_path)\n"
            "    if _mt5linux_status != 'ok':\n"
            "        raise RuntimeError(\n"
            "            'MT5 server search failed for ' + _mt5linux_server\n"
            "        )\n"
        )
        self.__conn.execute(code)

    def toggle_algo_trading(self):
        """Ask the Docker-side automation to send Ctrl+E to the MT5 window."""
        self.__conn.execute(
            "import os\n"
            "algo_trading_pipe = r'C:\\algo_trading'\n"
            "if not os.path.exists(algo_trading_pipe):\n"
            "    raise RuntimeError("
            "'Algo Trading hotkey control is only available in Docker containers'"
            ")\n"
            "with open(algo_trading_pipe, 'w') as pipe:\n"
            "    pipe.write('toggle')\n"
        )
