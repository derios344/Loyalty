from pathlib import Path

from fastapi import APIRouter, FastAPI

from app.config import settings
from app.routers import auth, customers, points, program, rewards
from app.web import mount_web

app = FastAPI(
    title="Loyalty API",
    version="0.5.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

api = APIRouter(prefix="/api")
api.include_router(auth.router)
api.include_router(program.router)
api.include_router(customers.router)
api.include_router(points.router)
api.include_router(rewards.router)


@api.get("/health")
def health():
    return {"status": "ok"}


app.include_router(api)

# El panel compilado vive en web/dist, salvo que WEB_DIST_DIR indique otra carpeta.
# Va al final: la ruta comodín captura todo lo que no coincidió con la API.
_default_dist = Path(__file__).resolve().parents[2] / "web" / "dist"
mount_web(app, Path(settings.web_dist_dir) if settings.web_dist_dir else _default_dist)