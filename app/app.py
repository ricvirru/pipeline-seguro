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

HOST_RE = re.compile(r"^[A-Za-z0-9.\-]{1,253}$")

def get_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER, name TEXT, role TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'ana', 'admin'), (2, 'beto', 'user')")
    return conn

@app.after_request
def security_headers(resp):
    # [FIX-7] Cabeceras que el escaner DAST (ZAP) espera encontrar
    resp.headers["Content-Security-Policy"] = "default-src 'self'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    resp.headers["Permissions-Policy"] = "geolocation=()"
    return resp

@app.route("/")
def index():
    return "<h1>Demo DevSecOps</h1><p>Rutas: /hello?name=, /user?name=, /ping?host=</p>"


@app.route("/hello")
def hello():
    name = request.args.get("name", "mundo")
    # [FIX-2] La entrada se escapa antes de devolverla
    return f"<h1>Hola {escape(name)}</h1>"


@app.route("/user")
def user():
    name = request.args.get("name", "")
    conn = get_db()
    # [FIX-3] Consulta parametrizada
    rows = conn.execute("SELECT id, name, role FROM users WHERE name = ?", (name,)).fetchall()
    return {"users": rows}


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    if not HOST_RE.match(host):
        return "host invalido", 400
    # [FIX-4] Sin shell, argumentos como lista y entrada validada
    out = subprocess.run(["ping", "-c", "1", host], capture_output=True, text=True, check=False)
    return out.stdout


def hash_password(password):
    # [FIX-5] scrypt (KDF pensado para contrasenas) con sal aleatoria
    salt = os.urandom(16)
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


if __name__ == "__main__":
    # [VULN-6] debug=True expone el depurador de Werkzeug (SAST + riesgo real de RCE)
    app.run(host="0.0.0.0", port=5000, debug=True)
