FROM python:3.10-slim

# Install system dependencies including network tools
RUN apt-get update && apt-get install -y \
    build-essential \
    python3-dev \
    libffi-dev \
    libssl-dev \
    libxml2-dev \
    libxslt-dev \
    nmap \
    whois \
    dnsutils \
    curl \
    iputils-ping \
    git \
    wget \
    tar \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

# Set Timezone
ENV TZ=Asia/Kolkata
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Install AssetFinder
RUN wget https://github.com/tomnomnom/assetfinder/releases/download/v0.1.1/assetfinder-linux-amd64-0.1.1.tgz \
    && tar -xvf assetfinder-linux-amd64-0.1.1.tgz \
    && mv assetfinder /usr/local/bin/ \
    && rm assetfinder-linux-amd64-0.1.1.tgz

WORKDIR /app

# Copy requirements first for cache optimization
COPY requirements_linux.txt .
RUN pip install --no-cache-dir -r requirements_linux.txt

# Copy the rest of the application
COPY . .
# Explicitly copy report templates to a dedicated directory (safe from volume overwrites)
RUN mkdir -p /app/templates
COPY astra_scripts/report.html /app/templates/
COPY astra_scripts/network_report.html /app/templates/
COPY astra_scripts/device_report.html /app/templates/

# Do NOT hardcode PORT — Railway injects it and proxies to that port.
# Hardcoding 5032 causes public URL 502 Bad Gateway.
ENV CLOUD_ENV=true
ENV HOST=0.0.0.0

EXPOSE 8080

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
