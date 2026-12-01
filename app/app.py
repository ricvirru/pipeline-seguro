# App Flask INTENCIONALMENTE VULNERABLE -- solo para la demo de la clase.
# Cada bloque marcado con [VULN-N] es un hallazgo que algun escaner va a detectar.
import hashlib
import sqlite3
import subprocess

from flask import Flask, request

app = Flask(__name__)

# [FIX-1] Los secretos vienen del entorno (en la nube: Secrets Manager / Key Vault), nunca del codigo
API_KEY = os.environ.get("API_KEY", "")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")


def get_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER, name TEXT, role TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'ana', 'admin'), (2, 'beto', 'user')")
    return conn


@app.route("/")
def index():
    return "<h1>Demo DevSecOps</h1><p>Rutas: /hello?name=, /user?name=, /ping?host=</p>"


@app.route("/hello")
def hello():
    name = request.args.get("name", "mundo")
    # [VULN-2] XSS reflejado: la entrada del usuario se devuelve sin escapar (SAST + DAST activo)
    return "<h1>Hola " + name + "</h1>"


@app.route("/user")
def user():
    name = request.args.get("name", "")
    conn = get_db()
    # [VULN-3] SQL injection: consulta armada por concatenacion (SAST + DAST activo)
    rows = conn.execute("SELECT id, name, role FROM users WHERE name = '" + name + "'").fetchall()
    return {"users": rows}


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    # [VULN-4] Command injection: shell=True con entrada del usuario (SAST)
    out = subprocess.run("ping -c 1 " + host, shell=True, capture_output=True, text=True)
    return out.stdout


def hash_password(password):
    # [VULN-5] Hash debil (MD5) para contrasenas (SAST)
    return hashlib.md5(password.encode()).hexdigest()


if __name__ == "__main__":
    # [VULN-6] debug=True expone el depurador de Werkzeug (SAST + riesgo real de RCE)
    app.run(host="0.0.0.0", port=5000, debug=True)
