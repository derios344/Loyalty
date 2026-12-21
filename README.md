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


## Roadmap

- [x] Hito 1: API base, modelos, migraciones y CRUD de clientes
- [x] Hito 2: autenticación (JWT) y comercios
- [x] Hito 3: motor de puntos en Rust
- [ ] Hito 4: ledger de puntos e integración Python → Rust
- [ ] Hito 5: premios y canjes
- [ ] Hito 6: panel web
- [ ] Hito 7: deploy en Railway y CI
