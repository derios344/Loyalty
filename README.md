## Requisitos
- Python 3.11+
- PostgreSQL 16
- Rust estable (para el motor de puntos, próximamente)

## Correr la API
cd api
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example ..\.env   # y completar valores
alembic upgrade head
uvicorn app.main:app --reload