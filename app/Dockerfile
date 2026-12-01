# [VULN-8] Imagen base desactualizada y sin usuario no-root (Trivy: imagen + misconfig)
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
EXPOSE 5000
CMD ["python", "app.py"]
