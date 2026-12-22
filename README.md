# Loyalty

Sistema de fidelización de clientes para comercios: los clientes acumulan puntos por sus compras y los canjean por premios.

> **Estado:** beta en desarrollo (v0.1.0 en camino).

## Arquitectura

```
Frontend (React)
      │
      ▼
API Python (FastAPI)   ← auth, comercios, clientes, premios
      │  HTTP
      ▼
Motor Rust (Axum)      ← cálculo de puntos y validación de canjes (próximamente)
      │
      ▼
PostgreSQL
```

- **`api/`**: API principal en Python con FastAPI, SQLAlchemy y Alembic.
- **`points-engine/`**: motor de puntos en Rust con Axum (Hito 3).
- **`web/`**: panel en React (Hito 6).

El saldo de cada cliente no se guarda como un número que se pisa: se calcula sumando un *ledger* de movimientos (`point_transactions`), donde cada suma o canje es una fila inmutable.

## Requisitos

- Python 3.11+
- PostgreSQL 16
- Rust estable (para el motor de puntos, próximamente)

## Configuración

1. Creá la base de datos y el usuario en PostgreSQL:

```sql
CREATE USER loyalty WITH PASSWORD 'loyalty';
CREATE DATABASE loyalty OWNER loyalty;
```

2. Copiá las variables de entorno y completalas:

```powershell
copy .env.example .env
```

3. Instalá las dependencias y aplicá las migraciones:

```powershell
cd api
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
```

En macOS/Linux, el entorno se activa con `source .venv/bin/activate`.

## Correr la API

```powershell
uvicorn app.main:app --reload
```

La documentación interactiva queda en <http://127.0.0.1:8000/docs>.

## Tests

```powershell
pytest
```

## Endpoints actuales

| Método | Ruta              | Descripción                     |
|--------|-------------------|---------------------------------|
| GET    | `/health`         | Estado del servicio             |
| POST   | `/customers`      | Crear cliente                   |
| GET    | `/customers`      | Listar clientes con su saldo    |
| GET    | `/customers/{id}` | Obtener un cliente con su saldo |
| POST   | `/auth/register`  | Registrar un comercio                  |
| POST   | `/auth/login`     | Obtener token de acceso                |
| GET    | `/auth/me`        | Datos del comercio autenticado         |
| GET    | `/program`                         | Ver la regla de puntos del comercio       |
| PUT    | `/program`                         | Cambiar centavos por punto                |
| POST   | `/customers/{id}/purchases`        | Registrar una compra y sumar puntos       |
| POST   | `/customers/{id}/redeem`           | Canjear puntos (validado por el motor)    |
| GET    | `/customers/{id}/transactions`     | Historial de movimientos                  |
| POST   | `/rewards`                                   | Crear un premio                            |
| GET    | `/rewards`                                   | Listar premios activos (`?include_inactive=true` para todos) |
| GET    | `/rewards/{id}`                              | Ver un premio                              |
| PATCH  | `/rewards/{id}`                              | Editar o desactivar un premio              |
| POST   | `/customers/{id}/rewards/{reward_id}/redeem` | Canjear un premio del catálogo             |

## Motor de puntos (Rust)

```powershell
cd points-engine
cargo test
cargo run
```

Escucha en el puerto `PORT` (por defecto 8080).

| Método | Ruta                | Descripción                                   |
|--------|---------------------|-----------------------------------------------|
| GET    | `/health`           | Estado del servicio                           |
| POST   | `/calculate`        | Puntos ganados por una compra (monto en centavos) |
| POST   | `/redeem/validate`  | Valida un canje y devuelve el saldo resultante |

## Consistencia de canjes

El saldo se calcula sobre un ledger de solo inserción. Para que dos canjes simultáneos
no gasten los mismos puntos, `redeem_points` bloquea la fila del cliente con
`SELECT ... FOR UPDATE` mientras lee el saldo, consulta al motor Rust y registra el
movimiento.

```powershell
# con la API (:8000) y el motor (:8080) corriendo
python scripts\check_concurrent_redeem.py
```

Lanza 5 canjes simultáneos por todo el saldo; solo uno debe prosperar.

La API necesita el motor en `ENGINE_URL`. En Windows usá `127.0.0.1` y no `localhost`
(`localhost` resuelve primero a IPv6 y agrega unos 2 segundos por llamada).
Los montos van siempre en centavos.


## Roadmap

- [x] Hito 1: API base, modelos, migraciones y CRUD de clientes
- [x] Hito 2: autenticación (JWT) y comercios
- [x] Hito 3: motor de puntos en Rust
- [x] Hito 4: ledger de puntos e integración Python → Rust
- [x] Hito 5: premios y canjes
- [ ] Hito 6: panel web
- [ ] Hito 7: deploy en Railway y CI
