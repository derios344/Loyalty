# Loyalty
[![CI](https://github.com/derios344/Loyalty/actions/workflows/ci.yml/badge.svg)](https://github.com/derios344/Loyalty/actions/workflows/ci.yml)

Sistema de fidelización para comercios: los clientes acumulan puntos por sus compras y los canjean por premios. Pensado para que cualquiera pueda descargarlo e instalarlo en su propio negocio.

> **Estado:** beta en desarrollo.

## Cómo funciona

```
Navegador ──▶ API Python (FastAPI) ──▶ PostgreSQL
              │   └─ sirve también el panel web (React)
              │
              └──▶ Motor de puntos (Rust, solo localhost)
```

- **`api/`**: API en Python (FastAPI, SQLAlchemy, Alembic). Autenticación, clientes, premios y ledger. También sirve el panel web ya compilado.
- **`points-engine/`**: motor en Rust (Axum). Calcula los puntos de una compra y valida los canjes.
- **`web/`**: panel en React + TypeScript (Vite).

Para el usuario final es una sola dirección: la API y el panel comparten puerto (la API vive bajo `/api`).

## Requisitos

- Python 3.11 o superior
- PostgreSQL 16
- Rust estable (para compilar el motor)
- Node.js LTS (para compilar el panel)

## Descarga (Windows)

La forma más simple: bajá el `.zip` de la última versión desde la pestaña
[Releases](../../releases). Ya incluye el motor y el panel compilados, así que
solo necesitás **Python 3.11+** y **PostgreSQL 16**.

1. Descomprimilo en una carpeta propia (por ejemplo `C:\Loyalty`).
2. Abrí PowerShell en esa carpeta y ejecutá:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

3. Abrí <http://127.0.0.1:8000> y creá la cuenta del dueño.

Para verificar la descarga, comparala con el archivo `.sha256` del release:

```powershell
Get-FileHash .\loyalty-v0.1.0-windows.zip -Algorithm SHA256
```

Si preferís compilar desde el código fuente, hacen falta además Rust y Node.js (ver abajo).

## Instalación

Los comandos son para Windows (PowerShell). En macOS o Linux cambian solo la activación del entorno (`source .venv/bin/activate`) y la copia del archivo (`cp`).

### 1. Base de datos

En `psql`, conectado como `postgres`:

```sql
CREATE USER loyalty WITH PASSWORD 'loyalty';
CREATE DATABASE loyalty OWNER loyalty;
```

Si instalás esto en un negocio real, usá una contraseña propia y reflejala en `DATABASE_URL`.

### 2. Variables de entorno

```powershell
copy .env.example .env
```

Generá un secreto propio para firmar las sesiones y pegalo en `JWT_SECRET`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Descripción |
|----------|-------------|
| `DATABASE_URL` | Conexión a PostgreSQL |
| `JWT_SECRET` | Clave para firmar los tokens de sesión (obligatoria, no la compartas) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración de la sesión (por defecto 60) |
| `ENGINE_URL` | Dirección del motor de puntos |

En Windows usá `127.0.0.1` y no `localhost` en `ENGINE_URL`: `localhost` resuelve primero a IPv6 y agrega unos 2 segundos por llamada.

### 3. API

Desde la raíz del proyecto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r api/requirements.txt
cd api
python -m alembic upgrade head
cd ..
```

### 4. Motor de puntos

```powershell
cd points-engine
cargo build --release
cd ..
```

### 5. Panel web

```powershell
cd web
npm install
npm run build
cd ..
```

## Uso

Hacen falta dos procesos, cada uno en su terminal (con PostgreSQL ya en marcha).

```powershell
# Terminal 1: motor de puntos
cd points-engine
cargo run --release
```

```powershell
# Terminal 2: API + panel (con el entorno virtual activado)
cd api
uvicorn app.main:app
```

Abrí <http://127.0.0.1:8000>. La documentación interactiva de la API está en <http://127.0.0.1:8000/api/docs>.

### Modo desarrollo

Con el panel en caliente (necesita la API y el motor corriendo):

```powershell
cd web
npm run dev
```

Abre en <http://localhost:5173>. El servidor de desarrollo reenvía `/api/*` a la API, por lo que no hace falta CORS. Para recargar la API automáticamente, usá `uvicorn app.main:app --reload`.

## API

Todas las rutas llevan el prefijo `/api`. Salvo `health` y las de autenticación, requieren `Authorization: Bearer <token>`. Cada comercio ve únicamente sus propios datos.

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/health` | Estado del servicio |
| POST | `/api/auth/register` | Registrar un comercio |
| POST | `/api/auth/login` | Obtener un token de acceso |
| GET | `/api/auth/me` | Datos del comercio autenticado |
| GET | `/api/program` | Ver la regla de puntos del comercio |
| PUT | `/api/program` | Cambiar cuántos centavos hay que gastar por punto |
| POST | `/api/customers` | Crear un cliente |
| GET | `/api/customers` | Listar clientes con su saldo |
| GET | `/api/customers/{id}` | Ver un cliente con su saldo |
| POST | `/api/customers/{id}/purchases` | Registrar una compra y sumar puntos |
| POST | `/api/customers/{id}/redeem` | Canjear una cantidad de puntos |
| GET | `/api/customers/{id}/transactions` | Historial de movimientos |
| POST | `/api/rewards` | Crear un premio |
| GET | `/api/rewards` | Listar premios activos (`?include_inactive=true` para todos) |
| GET | `/api/rewards/{id}` | Ver un premio |
| PATCH | `/api/rewards/{id}` | Editar o desactivar un premio |
| POST | `/api/customers/{id}/rewards/{reward_id}/redeem` | Canjear un premio del catálogo |

Los montos van siempre en **centavos enteros**.

### Motor de puntos

Expone tres rutas, sin prefijo. Solo debe llamarlo la API.

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servicio |
| POST | `/calculate` | Puntos ganados por una compra |
| POST | `/redeem/validate` | Valida un canje y devuelve el saldo resultante |

Escucha en `127.0.0.1:8080` por defecto (variables `HOST` y `PORT`).

## Decisiones de diseño

- **Ledger de solo inserción.** El saldo no es un número que se pisa: se calcula sumando los movimientos de `point_transactions`. Cada compra o canje es una fila que no se edita ni se borra, lo que da auditoría completa.
- **Dinero en centavos enteros.** Evita los errores de redondeo de los decimales binarios.
- **Canjes consistentes.** `redeem_points` bloquea la fila del cliente con `SELECT ... FOR UPDATE` mientras lee el saldo, consulta al motor y registra el movimiento. Dos canjes simultáneos del mismo cliente no pueden gastar los mismos puntos.
- **Motor sin estado.** Rust decide si una compra suma X puntos y si un canje es válido; PostgreSQL garantiza que se aplique una sola vez.
- **Los premios no se borran, se desactivan.** El historial de canjes sigue referenciando al premio.
- **Aislamiento entre comercios.** Un recurso que pertenece a otro comercio responde `404`, no `403`, para no revelar que existe.

Para comprobar la consistencia de los canjes, con la API y el motor corriendo:

```powershell
cd api
python scripts\check_concurrent_redeem.py
```

Lanza 5 canjes simultáneos por todo el saldo; solo uno debe prosperar.

## Seguridad

- **El motor de puntos no tiene autenticación.** Escucha solo en `127.0.0.1` y no debe exponerse a la red ni a internet. La única puerta de entrada es la API.
- Cambiá `JWT_SECRET` por un valor propio antes de usar el sistema con datos reales.
- Las contraseñas se guardan con hash Argon2, nunca en texto plano.
- El registro de comercios está abierto (`/api/auth/register`). Si vas a exponer el sistema a una red, tenelo en cuenta.

## Tests

```powershell
# API (con el entorno virtual activado)
cd api
pytest

# Motor de puntos
cd points-engine
cargo test

# Panel: compilación y lint
cd web
npm run build
npm run lint
```

## Estructura del proyecto

```
loyalty/
├── api/              # FastAPI, modelos, migraciones y tests
├── points-engine/    # Motor de puntos en Rust
├── web/              # Panel en React
├── .env.example
└── README.md
```

## Roadmap

- [x] Hito 1: API base, modelos, migraciones y CRUD de clientes
- [x] Hito 2: autenticación (JWT) y comercios
- [x] Hito 3: motor de puntos en Rust
- [x] Hito 4: ledger de puntos e integración Python → Rust
- [x] Hito 5: catálogo de premios y canje por premio
- [x] Hito 6: panel web
- [ ] Hito 7: instalación para terceros
  - [x] La API sirve el panel y vive bajo `/api`
  - [x] Registro cerrado tras el primer comercio
  - [x] Scripts de instalación y arranque
  - [x] Datos de demo
  - [ ] CI y releases con binarios precompilados
  - [ ] Guía de instalación, copias de seguridad y licencia