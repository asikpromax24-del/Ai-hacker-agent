FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs npm git curl build-essential zip unzip fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir requests flask beautifulsoup4 pytest \
    reportlab pypdf pdfplumber fpdf2
RUN useradd -m bot
USER bot
ENV PATH="/home/bot/.local/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app
COPY *.py /app/
CMD ["python", "/app/server.py"]
