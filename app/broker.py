from mt5linux import MetaTrader5
import os
import logging

logger = logging.getLogger("uvicorn")

class MT5Broker:
    def __init__(self):
        self.connected = False
        self.connect()

    def connect(self):
        # The bridge server is started by the Dockerfile's CMD.
        # Default mt5linux bridge address is localhost:18812.
        try:
            self.mt5 = MetaTrader5(host="localhost", port=18812)
            if not self.mt5.initialize():
                logger.error(f"MT5 bridge connection failed: {self.mt5.last_error()}")
                self.connected = False
            else:
                logger.info("MT5 bridge connected successfully")
                self.connected = True
        except Exception as e:
            logger.error(f"Failed to create MT5 bridge client: {e}")
            self.connected = False

    def calc_lot_size(self, balance, risk_pct, entry, sl, symbol):
        risk_amount = balance * (risk_pct / 100)
        sl_distance = abs(entry - sl)
        if sl_distance == 0:
            return 0.01
        lot = risk_amount / (sl_distance * 100)
        return max(0.01, min(round(lot, 2), 50.0))

    def place_order(self, symbol, side, volume, sl, tp):
        if not self.connected:
            self.connect()
            if not self.connected:
                return False

        order_type = self.mt5.ORDER_TYPE_BUY if side.upper() == "BUY" else self.mt5.ORDER_TYPE_SELL
        price = self.mt5.symbol_info_tick(symbol).ask if side.upper() == "BUY" else self.mt5.symbol_info_tick(symbol).bid

        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": float(sl),
            "tp": float(tp),
            "deviation": 20,
            "magic": 123456,
            "comment": "APEX",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }

        result = self.mt5.order_send(request)
        if result is None or result.retcode != self.mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result}")
            return False
        return True

broker = MT5Broker()
