import logging
import time


class UI:
    def __init__(self, conn):
        self.__conn = conn

    def search_server(self, server):
        if not server:
            logging.error("Server not provided")
            return
        self.__conn.execute(f'open("C:\\\\server", "w").write("{server}")')
        time.sleep(1)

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
