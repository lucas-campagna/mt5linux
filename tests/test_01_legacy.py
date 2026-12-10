import unittest
from unittest.mock import MagicMock, patch


class TestMetaTrader5Instantiation(unittest.TestCase):
    def setUp(self):
        self.dotenv_patcher = patch(
            "mt5linux.metatrader5.dotenv_values", return_value={}
        )
        self.dotenv_patcher.start()
        self.addCleanup(self.dotenv_patcher.stop)

        self.mock_runtime = MagicMock()
        self.mock_runtime.start_container.return_value = None
        self.mock_runtime._name = "test-container"

    @patch("mt5linux._container_manager.create_runtime")
    @patch("mt5linux._container_manager.rpyc")
    def test_meta_trader5_can_be_instantiated(self, mock_rpyc, mock_create_runtime):
        mock_rpyc.classic.connect.return_value = MagicMock()
        mock_create_runtime.return_value = self.mock_runtime

        from mt5linux import MetaTrader5

        mt5 = MetaTrader5(host="localhost", port=12345)
        self.assertIsNotNone(mt5)
        self.assertFalse(mt5.autostart)
        mock_create_runtime.assert_not_called()
        mock_rpyc.classic.connect.assert_called_once_with("localhost", 12345)
        self.assertEqual(mt5.container.port, 12345)
        self.assertEqual(mt5.container.status(), "not managed")

    @patch("mt5linux._container_manager.create_runtime")
    @patch("mt5linux._container_manager.rpyc")
    def test_autostart_starts_managed_container(
        self, mock_rpyc, mock_create_runtime
    ):
        mock_rpyc.classic.connect.return_value = MagicMock()
        self.mock_runtime.port = 12345
        self.mock_runtime.ui_port = 8080
        self.mock_runtime.vnc_port = 5902
        self.mock_runtime.container_name = "test-container"
        mock_create_runtime.return_value = self.mock_runtime

        from mt5linux import MetaTrader5

        mt5 = MetaTrader5(host="localhost", port=12345, autostart=True)

        mock_create_runtime.assert_called_once_with("auto")
        self.mock_runtime.start_container.assert_called_once()
        self.assertEqual(mt5.container.name, "test-container")
        self.assertEqual(mt5.container.vnc_port, 5902)
        self.assertTrue(mt5.autostart)


if __name__ == "__main__":
    unittest.main()
