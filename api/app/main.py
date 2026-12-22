from fastapi import FastAPI

from app.routers import auth, customers, points, program, rewards

app = FastAPI(title="Loyalty API", version="0.4.0")
app.include_router(auth.router)
app.include_router(program.router)
app.include_router(customers.router)
app.include_router(points.router)
app.include_router(rewards.router)


@app.get("/health")
def health():
    return {"status": "ok"}