#!/usr/bin/env python3
"""
Native Linux RPyC server for MT5 Linux container.
This replaces the Windows mt5server.exe binary for the RPyC service.
"""

import sys
import os
import signal
import time
from rpyc.utils.server import ThreadedServer
from rpyc.core.protocol import Connection
from rpyc.core.service import Service


class MT5Service(Service):
    """RPyC service that exposes MT5 functionality."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._mt5 = None

    def exposed_initialize(self, host=None, port=None, login=None, password=None, server=None, timeout=None):
        """Initialize MT5 connection."""
        # Import here to avoid circular imports
        import MetaTrader5 as mt5_module
        self._mt5 = mt5_module

        # Prepare initialization params
        params = {}
        if host:
            params['host'] = host
        if port:
            params['port'] = port
        if login:
            params['login'] = login
        if password:
            params['password'] = password
        if server:
            params['server'] = server
        if timeout:
            params['timeout'] = timeout

        result = self._mt5.initialize(**params)
        return result

    def exposed_shutdown(self):
        """Shutdown MT5 connection."""
        if self._mt5:
            self._mt5.shutdown()
        return True

    def exposed_account_info(self):
        """Get account info."""
        if self._mt5:
            info = self._mt5.account_info()
            return info._asdict() if info else None
        return None

    def exposed_terminal_info(self):
        """Get terminal info."""
        if self._mt5:
            info = self._mt5.terminal_info()
            return info._asdict() if info else None
        return None

    def exposed_symbol_info(self, symbol):
        """Get symbol info."""
        if self._mt5:
            info = self._mt5.symbol_info(symbol)
            return info._asdict() if info else None
        return None

    def exposed_symbols_get(self, group=None):
        """Get symbols."""
        if self._mt5:
            symbols = self._mt5.symbols_get(group)
            return [s._asdict() for s in symbols] if symbols else None
        return None

    def exposed_copy_rates_from_pos(self, symbol, timeframe, start_pos, count):
        """Copy rates from position."""
        if self._mt5:
            rates = self._mt5.copy_rates_from_pos(symbol, timeframe, start_pos, count)
            return rates.tolist() if rates is not None else None
        return None

    def exposed_copy_rates_from(self, symbol, timeframe, date_from, count):
        """Copy rates from date."""
        if self._mt5:
            rates = self._mt5.copy_rates_from(symbol, timeframe, date_from, count)
            return rates.tolist() if rates is not None else None
        return None

    def exposed_copy_rates_range(self, symbol, timeframe, date_from, date_to):
        """Copy rates range."""
        if self._mt5:
            rates = self._mt5.copy_rates_range(symbol, timeframe, date_from, date_to)
            return rates.tolist() if rates is not None else None
        return None

    def exposed_copy_ticks_from(self, symbol, date_from, count, flags):
        """Copy ticks from."""
        if self._mt5:
            ticks = self._mt5.copy_ticks_from(symbol, date_from, count, flags)
            return ticks.tolist() if ticks is not None else None
        return None

    def exposed_copy_ticks_range(self, symbol, date_from, date_to, flags):
        """Copy ticks range."""
        if self._mt5:
            ticks = self._mt5.copy_ticks_range(symbol, date_from, date_to, flags)
            return ticks.tolist() if ticks is not None else None
        return None

    def exposed_order_send(self, request):
        """Send order."""
        if self._mt5:
            result = self._mt5.order_send(request)
            return result._asdict() if result else None
        return None

    def exposed_order_check(self, request):
        """Check order."""
        if self._mt5:
            result = self._mt5.order_check(request)
            return result._asdict() if result else None
        return None

    def exposed_positions_get(self, symbol=None, ticket=None, group=None):
        """Get positions."""
        if self._mt5:
            positions = self._mt5.positions_get(symbol=symbol, ticket=ticket, group=group)
            return [p._asdict() for p in positions] if positions else None
        return None

    def exposed_orders_get(self, symbol=None, ticket=None, group=None):
        """Get orders."""
        if self._mt5:
            orders = self._mt5.orders_get(symbol=symbol, ticket=ticket, group=group)
            return [o._asdict() for o in orders] if orders else None
        return None

    def exposed_history_orders_get(self, date_from, date_to, group=None, position=None, ticket=None):
        """Get history orders."""
        if self._mt5:
            orders = self._mt5.history_orders_get(date_from, date_to, group=group, position=position, ticket=ticket)
            return [o._asdict() for o in orders] if orders else None
        return None

    def exposed_history_deals_get(self, date_from, date_to, group=None, position=None, ticket=None):
        """Get history deals."""
        if self._mt5:
            deals = self._mt5.history_deals_get(date_from, date_to, group=group, position=position, ticket=ticket)
            return [d._asdict() for d in deals] if deals else None
        return None

    def exposed_version(self):
        """Get MT5 version."""
        if self._mt5:
            return self._mt5.version()
        return None

    def exposed_last_error(self):
        """Get last error."""
        if self._mt5:
            return self._mt5.last_error()
        return None

    def exposed_market_book_add(self, symbol):
        """Add market book."""
        if self._mt5:
            return self._mt5.market_book_add(symbol)
        return False

    def exposed_market_book_get(self, symbol):
        """Get market book."""
        if self._mt5:
            book = self._mt5.market_book_get(symbol)
            return [b._asdict() for b in book] if book else None
        return None

    def exposed_market_book_release(self, symbol):
        """Release market book."""
        if self._mt5:
            return self._mt5.market_book_release(symbol)
        return False


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=18812)
    args = parser.parse_args()

    print(f"Starting MT5 RPyC server on {args.host}:{args.port}")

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
        print("Shutting down RPyC server...")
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
