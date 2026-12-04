import os
import sys
import time

from mt5linux import MetaTrader5

mt5_login = os.environ.get("MT5_LOGIN")
mt5_password = os.environ.get("MT5_PASSWORD")
mt5_server = os.environ.get("MT5_SERVER")

if not (mt5_login and mt5_password and mt5_server):
    sys.exit(1)

print("Calling MetaTrader5")
mt5 = MetaTrader5(
    mt5_login=mt5_login,
    mt5_password=mt5_password,
    mt5_server=mt5_server,
    ui_host="192.168.0.101",
    autostart=True,
)

time.sleep(5)

print("initializing...")
if mt5.initialize():
    print("success!")
else:
    print("fail")
