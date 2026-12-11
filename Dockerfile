FROM lprett/mt5linux:latest

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Start the mt5linux bridge and the FastAPI webhook together.
# The bridge listens on port 18812; the webhook listens on 8000.
CMD ["sh", "-c", "mt5linux-server & uvicorn app.webhook:app --host 0.0.0.0 --port 8000"]
