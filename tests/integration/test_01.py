import os
import unittest

from dotenv import load_dotenv

from mt5linux import MetaTrader5

load_dotenv()


class TestBasicContainerInitialization(unittest.TestCase):
    def test_basic_container_initialization(self):
        mt5 = MetaTrader5(autostart=True)
        assert mt5.initialize(
            server=os.environ["MT5_SERVER"],
            login=int(os.environ["MT5_LOGIN"]),
            password=os.environ["MT5_PASSWORD"],
        )


if __name__ == "__main__":
    unittest.main()
