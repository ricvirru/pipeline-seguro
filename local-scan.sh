#!/usr/bin/env bash
# Los mismos controles del pipeline, pero corriendo en tu maquina (para la demo "en vivo" sin esperar a GitHub).
# Requiere Docker. Uso: ./local-scan.sh [app|solucion]
set -u
DIR="${1:-app}"
echo "=== 1/4 Secretos (Gitleaks) sobre el directorio $DIR ==="
docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest dir "/repo/$DIR" --no-banner --redact || true

echo; echo "=== 2/4 SAST (Semgrep) ==="
docker run --rm -v "$PWD:/src" semgrep/semgrep:1.186.0 \
  semgrep scan --config p/python --config p/flask --config p/owasp-top-ten --metrics=off "/src/$DIR" || true

echo; echo "=== 3/4 SCA + Dockerfile + imagen (Trivy v0.69.3) ==="
docker run --rm -v "$PWD:/src" aquasec/trivy:0.69.3 fs --scanners vuln,misconfig --severity HIGH,CRITICAL --ignore-unfixed "/src/$DIR" || true

echo; echo "=== 4/4 DAST (ZAP baseline) contra la app en ejecucion ==="
docker build -t demo-app:local "$DIR" >/dev/null
docker rm -f demo-app >/dev/null 2>&1
docker run -d --name demo-app -p 5000:5000 demo-app:local >/dev/null
sleep 5
docker run --rm --add-host=host.docker.internal:host-gateway -v "$PWD:/zap/wrk/:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://host.docker.internal:5000 -c zap-rules.tsv -r zap-report-local.html -I || true
docker rm -f demo-app >/dev/null
echo; echo "Reporte de ZAP: zap-report-local.html"
