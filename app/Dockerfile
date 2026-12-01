FROM python:3.12-slim

# [FIX-8] Usuario sin privilegios
RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
USER appuser
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/')" || exit 1

# [FIX-6] Servidor WSGI de produccion, sin modo debug
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
