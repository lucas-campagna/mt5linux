#!/usr/bin/env python3
"""
MT5 RPyC Server - Windows executable (compiled with PyInstaller)
Runs inside Wine to expose MetaTrader5 API via RPyC to Linux Python client.
"""
import sys
import os
import signal
import time
import argparse
import logging

# Import MetaTrader5 at top level so PyInstaller detects it
import MetaTrader5 as mt5

# Add the MetaTrader5 package path
sys.path.insert(0, os.path.join(os.environ.get('WINEPREFIX', 'C:/'), 'MT5'))
from rpyc.utils.server import ThreadedServer
from rpyc.core.service import Service

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


class MT5Service(Service):
    """RPyC service exposing MetaTrader5 API."""
    
    __module__ = 'mt5server'
    
    def getmodule(self, *args, **kwargs):
        """Return module name for RPyC introspection compatibility."""
        return self.__module__
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._initialized = False

    def exposed_eval(self, code: str):
        """Evaluate Python code in the container."""
        import traceback
        try:
            result = eval(code)
            return result
        except Exception as e:
            logger.error(f"eval error: {e}\n{traceback.format_exc()}")
            raise

    def exposed_execute(self, code: str):
        """Execute Python code in the container."""
        import traceback
        try:
            exec(code)
            return None
        except Exception as e:
            logger.error(f"execute error: {e}\n{traceback.format_exc()}")
            raise

    @property
    def namespace(self):
        """Return namespace for RPyC classic.connect compatibility."""
        return {}
    
    def exposed_initialize(self, **kwargs):
        """Initialize MT5 connection."""
        logger.info(f"MT5 initialize called with: {kwargs}")
        try:
            # Use the top-level mt5 import
            result = mt5.initialize(**kwargs)
            self._initialized = result
            logger.info(f"MT5 initialize result: {result}")
            return result
        except Exception as e:
            logger.error(f"MT5 initialize error: {e}")
            return False
    
    def exposed_shutdown(self):
        """Shutdown MT5 connection."""
        logger.info("MT5 shutdown called")
        try:
            mt5.shutdown()
            self._initialized = False
            return True
        except Exception as e:
            logger.error(f"MT5 shutdown error: {e}")
            return False
    
    def exposed_account_info(self):
        """Get account info."""
        try:
            info = mt5.account_info()
            return info._asdict() if info else None
        except Exception as e:
            logger.error(f"account_info error: {e}")
            return None
    
    def exposed_terminal_info(self):
        """Get terminal info."""
        try:
            info = mt5.terminal_info()
            return info._asdict() if info else None
        except Exception as e:
            logger.error(f"terminal_info error: {e}")
            return None
    
    def exposed_version(self):
        """Get MT5 version."""
        try:
            return mt5.version()
        except Exception as e:
            logger.error(f"version error: {e}")
            return None
    
    def exposed_last_error(self):
        """Get last error."""
        try:
            return mt5.last_error()
        except Exception as e:
            logger.error(f"last_error error: {e}")
            return None
    
    # Symbol info methods
    def exposed_symbol_info(self, symbol):
        try:
            info = mt5.symbol_info(symbol)
            return info._asdict() if info else None
        except Exception as e:
            logger.error(f"symbol_info error: {e}")
            return None
    
    def exposed_symbol_info_tick(self, symbol):
        try:
            info = mt5.symbol_info_tick(symbol)
            return info._asdict() if info else None
        except Exception as e:
            logger.error(f"symbol_info_tick error: {e}")
            return None
    
    def exposed_symbol_select(self, symbol, enable):
        try:
            return mt5.symbol_select(symbol, enable)
        except Exception as e:
            logger.error(f"symbol_select error: {e}")
            return False
    
    def exposed_symbols_get(self, group=None):
        try:
            symbols = mt5.symbols_get(group)
            return [s._asdict() for s in symbols] if symbols else None
        except Exception as e:
            logger.error(f"symbols_get error: {e}")
            return None
    
    def exposed_symbols_total(self):
        try:
            return mt5.symbols_total()
        except Exception as e:
            logger.error(f"symbols_total error: {e}")
            return 0
    
    # Market data methods
    def exposed_copy_rates_from_pos(self, symbol, timeframe, start_pos, count):
        try:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, start_pos, count)
            return rates.tolist() if rates is not None else None
        except Exception as e:
            logger.error(f"copy_rates_from_pos error: {e}")
            return None
    
    def exposed_copy_rates_from(self, symbol, timeframe, date_from, count):
        try:
            rates = mt5.copy_rates_from(symbol, timeframe, date_from, count)
            return rates.tolist() if rates is not None else None
        except Exception as e:
            logger.error(f"copy_rates_from error: {e}")
            return None
    
    def exposed_copy_rates_range(self, symbol, timeframe, date_from, date_to):
        try:
            rates = mt5.copy_rates_range(symbol, timeframe, date_from, date_to)
            return rates.tolist() if rates is not None else None
        except Exception as e:
            logger.error(f"copy_rates_range error: {e}")
            return None
    
    def exposed_copy_ticks_from(self, symbol, date_from, count, flags):
        try:
            ticks = mt5.copy_ticks_from(symbol, date_from, count, flags)
            return ticks.tolist() if ticks is not None else None
        except Exception as e:
            logger.error(f"copy_ticks_from error: {e}")
            return None
    
    def exposed_copy_ticks_range(self, symbol, date_from, date_to, flags):
        try:
            ticks = mt5.copy_ticks_range(symbol, date_from, date_to, flags)
            return ticks.tolist() if ticks is not None else None
        except Exception as e:
            logger.error(f"copy_ticks_range error: {e}")
            return None
    
    # Trading methods
    def exposed_order_send(self, request):
        try:
            result = mt5.order_send(request)
            return result._asdict() if result else None
        except Exception as e:
            logger.error(f"order_send error: {e}")
            return None
    
    def exposed_order_check(self, request):
        try:
            result = mt5.order_check(request)
            return result._asdict() if result else None
        except Exception as e:
            logger.error(f"order_check error: {e}")
            return None
    
    def exposed_positions_get(self, symbol=None, ticket=None, group=None):
        try:
            positions = mt5.positions_get(symbol=symbol, ticket=ticket, group=group)
            return [p._asdict() for p in positions] if positions else None
        except Exception as e:
            logger.error(f"positions_get error: {e}")
            return None
    
    def exposed_orders_get(self, symbol=None, ticket=None, group=None):
        try:
            orders = mt5.orders_get(symbol=symbol, ticket=ticket, group=group)
            return [o._asdict() for o in orders] if orders else None
        except Exception as e:
            logger.error(f"orders_get error: {e}")
            return None
    
    def exposed_history_orders_get(self, date_from, date_to, group=None, position=None, ticket=None):
        try:
            orders = mt5.history_orders_get(date_from, date_to, group=group, position=position, ticket=ticket)
            return [o._asdict() for o in orders] if orders else None
        except Exception as e:
            logger.error(f"history_orders_get error: {e}")
            return None
    
    def exposed_history_deals_get(self, date_from, date_to, group=None, position=None, ticket=None):
        try:
            deals = mt5.history_deals_get(date_from, date_to, group=group, position=position, ticket=ticket)
            return [d._asdict() for d in deals] if deals else None
        except Exception as e:
            logger.error(f"history_deals_get error: {e}")
            return None
    
    # Market book
    def exposed_market_book_add(self, symbol):
        try:
            return mt5.market_book_add(symbol)
        except Exception as e:
            logger.error(f"market_book_add error: {e}")
            return False
    
    def exposed_market_book_get(self, symbol):
        try:
            book = mt5.market_book_get(symbol)
            return [b._asdict() for b in book] if book else None
        except Exception as e:
            logger.error(f"market_book_get error: {e}")
            return None
    
    def exposed_market_book_release(self, symbol):
        try:
            return mt5.market_book_release(symbol)
        except Exception as e:
            logger.error(f"market_book_release error: {e}")
            return False

    def exposed_search_server(self, server_name: str) -> bool:
        """Search for a server in MT5 terminal via the FIFO mechanism."""
        if not server_name:
            logger.error("Server name not provided")
            return False
        
        import os
        import time
        import uuid
        
        request_id = uuid.uuid4().hex
        request_path = r"C:\server"
        result_path = rf"C:\server_search_done\{request_id}"
        
        logger.info(f"Searching for server: {server_name}")
        
        # Write server name to request FIFO
        try:
            with open(request_path, 'w') as f:
                f.write(f"{request_id}\t{server_name}\n")
        except Exception as e:
            logger.error(f"Failed to write to request FIFO: {e}")
            return False
        
        # Wait for result
        deadline = time.time() + 60
        while not os.path.exists(result_path):
            if time.time() >= deadline:
                logger.error(f"Timeout waiting for server search: {server_name}")
                return False
            time.sleep(0.1)
        
        try:
            with open(result_path, 'r') as f:
                status = f.read().strip()
            os.remove(result_path)
            return status == 'ok'
        except Exception as e:
            logger.error(f"Error reading search result: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(description='MT5 RPyC Server')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=18812, help='Port to bind to')
    args = parser.parse_args()
    
    logger.info(f"Starting MT5 RPyC Server on {args.host}:{args.port}")
    
    server = ThreadedServer(
        MT5Service,
        hostname=args.host,
        port=args.port,
        protocol_config={
            'allow_public_attrs': True,
            'allow_pickle': True,
            'allow_getattr': True,
            'allow_setattr': True,
            'allow_delattr': True,
        }
    )
    
    def signal_handler(signum, frame):
        logger.info("Shutting down MT5 RPyC Server...")
        server.close()
        sys.exit(0)
    
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        server.start()
    except KeyboardInterrupt:
        pass
    finally:
        server.close()


if __name__ == '__main__':
    main()