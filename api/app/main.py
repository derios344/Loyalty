from fastapi import APIRouter, FastAPI

from app.routers import auth, customers, points, program, rewards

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