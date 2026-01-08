FROM python:3.13-slim

WORKDIR /app
COPY . /app

RUN apt-get update && \
    apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    chromium \
    && rm -rf /var/lib/apt/lists/* && \
    pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

EXPOSE 29997
CMD ["python", "api.py"]

# docker build -t geetest-api .
# docker run -d -p 29997:29997 geetest-api