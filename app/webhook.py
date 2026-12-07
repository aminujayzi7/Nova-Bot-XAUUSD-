# app/webhook.py
from fastapi import FastAPI, Request, HTTPException
import uvicorn
import os
import logging
from app.broker import broker

app = FastAPI()
logger = logging.getLogger("uvicorn")

@app.post("/webhook")
async def receive_webhook(request: Request):
    try:
        data = await request.json()
        logger.info(f"Received APEX signal: {data}")

        side = data.get("action")      # "BUY" or "SELL"
        symbol = data.get("symbol")    # "XAUUSD"
        entry = float(data.get("entry"))
        sl = float(data.get("sl"))
        tp = float(data.get("tp"))

        # Calculate lot size (risk 0.5% of $10,000)
        lot_size = broker.calc_lot_size(10000, 0.5, entry, sl, symbol)
        
        # Execute Trade
        result = broker.place_order(symbol, side, lot_size, sl, tp)
        
        if result:
            return {"status": "success", "message": f"Executed {side} at {entry}"}
        else:
            return {"status": "error", "message": "MT5 execution failed"}

    except Exception as e:
        logger.error(f"Webhook Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def health_check():
    return {"status": "ok", "bot": "APEX ASSIS XAUUSD"}
