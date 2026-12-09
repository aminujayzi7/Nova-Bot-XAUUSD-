FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive

# 1. Add 32-bit architecture support (Fixes the exact error in your screenshot)
RUN dpkg --add-architecture i386

# 2. Install Wine, Python, and required tools
RUN apt-get update && apt-get install -y \
    wget \
    xvfb \
    python3 \
    python3-pip \
    wine64 \
    wine32 \
    && rm -rf /var/lib/apt/lists/*

# 3. Setup Wine environment
ENV WINEPREFIX=/root/.wine
ENV WINEARCH=win64
ENV DISPLAY=:99

# 4. Set working directory and install Python dependencies
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# 5. Copy your app code
COPY . .

# 6. Download and install MT5 (using xvfb for virtual display)
RUN wget https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe && \
    xvfb-run -a wine mt5setup.exe /auto && \
    rm mt5setup.exe

# 7. Start the server
CMD ["uvicorn", "app.webhook:app", "--host", "0.0.0.0", "--port", "8000"]
