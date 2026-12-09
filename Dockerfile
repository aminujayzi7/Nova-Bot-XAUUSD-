FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive

# Add 32-bit support for MT5
RUN dpkg --add-architecture i386

# Install Wine, Python, and dependencies
RUN apt-get update && apt-get install -y \
    wget \
    xvfb \
    python3 \
    python3-pip \
    wine64 \
    wine32 \
    && rm -rf /var/lib/apt/lists/*

ENV WINEPREFIX=/root/.wine
ENV WINEARCH=win64
ENV DISPLAY=:99

WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY . .

# Install MT5 silently
RUN wget https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe && \
    xvfb-run -a wine mt5setup.exe /auto && \
    rm mt5setup.exe

CMD ["uvicorn", "app.webhook:app", "--host", "0.0.0.0", "--port", "8000"]
