# Use a pre-built image that has MT5 and Wine ready
FROM lprett/mt5linux:latest

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy your application code
COPY . .

EXPOSE 8000

# Start the mt5linux bridge server in the background,
# then start your FastAPI webhook
CMD ["sh", "-c", "mt5linux-server & uvicorn app.webhook:app --host 0.0.0.0 --port 8000"]
