import pandas as pd
import numpy as np
import logging
from app.broker import broker

logger = logging.getLogger("uvicorn")

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def calculate_atr(df, period=14):
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    return true_range.rolling(period).mean()

def verify_trade_signal(symbol, action, tv_entry, tv_sl, tv_tp):
    """
    Gatekeeper: Verifies the incoming TradingView signal against live MT5 data.
    Returns (True, "Reason") if safe to trade, or (False, "Reason") if blocked.
    """
    try:
        # 1. Fetch the last 100 M5 candles directly from MT5
        rates = broker.mt5.copy_rates_from_pos(symbol, broker.mt5.TIMEFRAME_M5, 0, 100)
        if rates is None or len(rates) < 50:
            return False, "Gatekeeper: Not enough MT5 data to verify."

        df = pd.DataFrame(rates)
        
        # 2. Calculate Indicators (matching your Pine Script)
        df['ema20'] = df['close'].ewm(span=20, adjust=False).mean()
        df['ema50'] = df['close'].ewm(span=50, adjust=False).mean()
        df['rsi'] = calculate_rsi(df['close'], 14)
        df['atr'] = calculate_atr(df, 14)

        current_close = df['close'].iloc[-1]
        current_ema20 = df['ema20'].iloc[-1]
        current_ema50 = df['ema50'].iloc[-1]
        current_rsi = df['rsi'].iloc[-1]
        current_atr = df['atr'].iloc[-1]

        # 3. Approximate the Squeeze Box (High/Low of the recent consolidation)
        box_high = df['high'].iloc[-15:-1].max()
        box_low = df['low'].iloc[-15:-1].min()

        # 4. Apply the APEX ASSIS Rules
        if action.upper() == "BUY":
            # Check 1: Local Trend and Momentum
            if not (current_ema20 > current_ema50 and current_rsi > 50):
                return False, f"Trend mismatch (EMA20: {current_ema20:.2f}, EMA50: {current_ema50:.2f}, RSI: {current_rsi:.2f})"
            
            # Check 2: Breakout Confirmation (Is price actually above the box?)
            if current_close < box_high:
                return False, f"Price {current_close:.2f} hasn't broken Box High {box_high:.2f} locally."

            # Check 3: Verify TV's SL/TP math (SL should be below entry)
            if tv_sl >= tv_entry or tv_tp <= tv_entry:
                return False, "Invalid SL/TP geometry received from TradingView."

            return True, "Buy signal verified perfectly."

        elif action.upper() == "SELL":
            # Check 1: Local Trend and Momentum
            if not (current_ema20 < current_ema50 and current_rsi < 50):
                return False, f"Trend mismatch (EMA20: {current_ema20:.2f}, EMA50: {current_ema50:.2f}, RSI: {current_rsi:.2f})"
            
            # Check 2: Breakout Confirmation
            if current_close > box_low:
                return False, f"Price {current_close:.2f} hasn't broken Box Low {box_low:.2f} locally."

            # Check 3: Verify TV's SL/TP math
            if tv_sl <= tv_entry or tv_tp >= tv_entry:
                return False, "Invalid SL/TP geometry received from TradingView."

            return True, "Sell signal verified perfectly."

        return False, "Unknown action type."

    except Exception as e:
        logger.error(f"Gatekeeper Error: {e}")
        return False, f"Gatekeeper System Error: {e}"
