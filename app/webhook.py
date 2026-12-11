from fastapi import FastAPI, Request, HTTPException
import uvicorn
import os
import requests
import logging
from app.broker import broker
from app.apex_checker import verify_trade_signal  # <-- Import the Gatekeeper

app = FastAPI()
logger = logging.getLogger("uvicorn")

def send_telegram(msg):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if token and chat_id:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": msg})

@app.post("/webhook")
async def receive_webhook(request: Request):
    try:
        data = await request.json()
        logger.info(f"Received signal: {data}")

        side = data.get("action")
        symbol = data.get("symbol")
        entry = float(data.get("entry"))
        sl = float(data.get("sl"))
        tp = float(data.get("tp"))
        is_demo = os.getenv("IS_DEMO", "true").lower() == "true"

        mode = "DEMO 🧪" if is_demo else "REAL 🔥"

        # ══════════════════════════════════════════════════════════
        # RUN THE GATEKEEPER (Sanity Check)
        # ══════════════════════════════════════════════════════════
        is_safe, reason = verify_trade_signal(symbol, side, entry, sl, tp)
        
        if not is_safe:
            msg = f"🚫 {mode} TRADE BLOCKED\n{side} {symbol}\nReason: {reason}"
            send_telegram(msg)
            logger.warning(msg)
            return {"status": "blocked", "message": reason}

        # ══════════════════════════════════════════════════════════
        # IF SAFE, EXECUTE
        # ══════════════════════════════════════════════════════════
        send_telegram(f"⚡ {mode} Signal VERIFIED\n{side} {symbol}\nEntry: {entry}\nSL: {sl}\nTP: {tp}")

        lot_size = broker.calc_lot_size(10000, 0.5, entry, sl, symbol)
        result = broker.place_order(symbol, side, lot_size, sl, tp)
        
        if result:
            send_telegram(f"✅ {mode} Trade Executed: {side} {symbol} | Lots: {lot_size}")
            return {"status": "success"}
        else:
            send_telegram(f"❌ {mode} Trade Failed. Check MT5 connection.")
            return {"status": "error"}

    except Exception as e:
        logger.error(f"Webhook Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def health_check():
    return {"status": "ok", "bot": "APEX XAUUSD"}
