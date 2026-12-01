# Laboratorio 1 — Pipeline de CI/CD con seguridad integrada (DevSecOps)

**Formato:** demo del docente (los alumnos observan). **Duración:** ~30 min. **Costo:** $0 — corre en GitHub Actions
(o local con Docker); no necesita cuenta de AWS ni de Azure.

La idea: una app Flask **intencionalmente vulnerable** pasa por un pipeline con cuatro controles. Se ve cómo falla
(rojo), se corrige, y se ve cómo pasa (verde). Es el diagrama de la diapositiva "CI/CD con SAST y DAST" hecho real.

## Qué hay en la carpeta

```
lab1-pipeline-seguro/
├── .github/workflows/
│   ├── devsecops.yml      <- el pipeline (4 jobs de seguridad)
│   └── codeql.yml         <- SAST alternativo, opcional, se lanza a mano
├── app/                   <- app VULNERABLE (se sube en el primer push)
│   ├── app.py             <- 6 hallazgos marcados como [VULN-n]
│   ├── requirements.txt   <- dependencias con CVEs conocidos
│   └── Dockerfile         <- imagen vieja y sin usuario no-root
├── solucion/              <- versión CORREGIDA (está en .gitignore: no se sube hasta el "commit de arreglo")
├── zap-rules.tsv          <- convierte en FAIL las cabeceras de seguridad faltantes
├── .semgrep/demo-rules.yml<- reglas locales mínimas para probar Semgrep sin internet
├── sonarqube/             <- SonarQube Community local (opcional)
└── local-scan.sh          <- los mismos controles, corriendo en tu máquina
```

## Qué detecta cada control

| Job | Herramienta | Tipo | Qué encuentra en la app vulnerable |
|---|---|---|---|
| 1 | Gitleaks | Secretos | `API_KEY` y `DB_PASSWORD` escritas en `app.py` |
| 2 | Semgrep | **SAST** | SQL injection, command injection (`shell=True`), XSS reflejado, MD5, Flask `debug=True` |
| 3 | Trivy `fs` | **SCA** | CVEs en `Flask 2.2.2`, `Werkzeug 2.2.2`, `requests 2.28.0` |
| 3 | Trivy `config` | IaC / Dockerfile | Contenedor corriendo como root |
| 3 | Trivy `image` | Imagen | CVEs del SO base y de las librerías instaladas |
| 4 | OWASP ZAP baseline | **DAST** (pasivo) | Faltan CSP, `X-Frame-Options`, `X-Content-Type-Options` |

> Los CVEs exactos que muestre Trivy dependen de la base de datos del día; la lista cambia con el tiempo. Lo que importa
> para la clase es que **falla** con las versiones viejas y **pasa** con las corregidas.

## Preparación (antes de la clase, ~10 min)

1. Creá un repositorio **nuevo y de prueba** en GitHub (público es lo más simple: CodeQL y los minutos de Actions son gratis).
2. Desde esta carpeta:
   ```bash
   git init -b main
   git add .
   git commit -m "App de demo (vulnerable)"
   git remote add origin https://github.com/<tu-usuario>/demo-devsecops.git
   git push -u origin main
   ```
   - Si GitHub **bloquea el push** por "secret scanning push protection", es una demostración más de seguridad: usá el
     enlace que te da para permitirlo en este repo de prueba, o cambiá el valor de `API_KEY` por otra cadena aleatoria.
3. Abrí la pestaña **Actions** y dejá correr el primer pipeline. Tarda 3-5 minutos: conviene tenerlo ya corrido antes de empezar.
4. **Nunca** uses claves reales en este laboratorio. Las que están en `app.py` son inventadas.

## Guion de la demo

### Parte A — Mostrar el pipeline en rojo (8 min)
1. Mostrar el workflow `devsecops.yml`: son 4 jobs en paralelo, cada uno un control (relacionarlo con el diagrama).
2. Abrir cada job fallido y leer el hallazgo:
   - **Secretos:** la línea exacta con la clave.
   - **SAST:** el mensaje de Semgrep apuntando a la línea con la concatenación SQL.
   - **Trivy:** la tabla de CVEs con "versión instalada → versión corregida".
   - **DAST:** bajar el artefacto `zap-report` y abrir el HTML.
3. Pregunta para la clase: *¿cuál de estos hallazgos aparecería solo con el SAST y cuál solo con el DAST?*
   (SQL injection en el código → SAST; cabeceras HTTP faltantes → solo se ven con la app corriendo → DAST.)

### Parte B — Mostrar el ataque real (5 min, opcional)
Con la app levantada (`docker run -p 5000:5000 ...` desde `app/`):
```bash
curl "http://localhost:5000/user?name=' OR '1'='1"      # devuelve TODOS los usuarios
curl "http://localhost:5000/hello?name=<script>alert(1)</script>"   # el HTML vuelve sin escapar
```
Esto es lo que un **DAST activo** intentaría automáticamente. El baseline del pipeline es pasivo y no lo hace; para verlo:
```bash
docker run --rm --add-host=host.docker.internal:host-gateway -v "$PWD:/zap/wrk/:rw" \
  ghcr.io/zaproxy/zaproxy:stable zap-full-scan.py -t http://host.docker.internal:5000 -r zap-full.html -m 3
```

### Parte C — Corregir y ver el verde (10 min)
```bash
cp solucion/* app/
git add app && git commit -m "Corrige hallazgos de seguridad" && git push
```
Recorrer el diff: parametrización SQL, `escape()`, lista de argumentos sin shell, `scrypt`, secretos por variable de
entorno, gunicorn en lugar de `debug=True`, usuario no-root, cabeceras de seguridad, dependencias actualizadas.
El pipeline debería quedar verde.

**Punto para remarcar:** aunque el pipeline esté verde, la clave que estuvo en el commit anterior **sigue en el historial de Git**.
Una clave filtrada se **rota**, no alcanza con borrarla del código.

### Parte D — Alternativas (opcional)
- **SonarQube** (el de la teoría): `cd sonarqube && docker compose up -d`, entrar a `http://localhost:9000`, crear un
  proyecto y un token, y correr:
  ```bash
  docker run --rm --add-host=host.docker.internal:host-gateway -v "$PWD/..:/usr/src" \
    -w /usr/src/sonarqube -e SONAR_HOST_URL=http://host.docker.internal:9000 -e SONAR_TOKEN=<tu-token> \
    sonarsource/sonar-scanner-cli
  ```
- **CodeQL**: Actions → "CodeQL (SAST alternativo)" → Run workflow. Los resultados aparecen en *Security → Code scanning*.
- **Sin esperar a GitHub:** `./local-scan.sh app` y `./local-scan.sh solucion` corren los mismos cuatro controles en tu máquina.

## Supply chain: ¿quién vigila al vigilante? (diapositiva aparte)

En marzo de 2026 la acción `aquasecurity/trivy-action` (y el binario de Trivy v0.69.4) fueron comprometidos: los atacantes
redirigieron casi todos los *tags* de versión a código malicioso, y los pipelines que usaban `@v0.x` ejecutaron ese código
con acceso a sus secretos. Por eso este workflow:

- fija **cada acción de terceros por SHA de commit completo** (con el tag como comentario), que es lo único inmutable;
- fija la versión de Trivy a una que el aviso de Aqua Security marca como segura;
- usa `permissions: contents: read` (mínimo privilegio para el `GITHUB_TOKEN`).

Para actualizar un pin: `git ls-remote --tags https://github.com/<owner>/<repo> 'refs/tags/<tag>*'` y usar el SHA del commit
(la línea terminada en `^{}` si existe). Herramientas como Dependabot pueden mantener esos SHA al día.

## Si algo no funciona

- **Gitleaks pide licencia:** solo en organizaciones de GitHub. Usá una cuenta personal o `./local-scan.sh`.
- **Semgrep no baja las reglas:** el runner necesita internet (los paquetes `p/...` vienen del registry). Para probar sin red,
  `semgrep scan --config .semgrep/demo-rules.yml app/`.
- **ZAP no llega a la app:** en el pipeline se usa `--network host`; en Docker Desktop (Windows/Mac) usá `host.docker.internal`
  como en `local-scan.sh`.
- **El pipeline queda en rojo con la versión corregida:** una versión nueva de Trivy puede encontrar CVEs nuevos en las
  dependencias; actualizá los pines de `solucion/requirements.txt` y la imagen base.
