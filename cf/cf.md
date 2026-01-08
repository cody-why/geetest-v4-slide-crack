FROM python:3

RUN git clone https://github.com/Xewdy444/CF-Clearance-Scraper.git /app

WORKDIR /app

RUN apt-get update \
    && apt-get install -y \
    chromium  \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt

ENTRYPOINT [ "python", "main.py" ]