from fastapi import FastAPI

from app.routers import auth, customers

app = FastAPI(title="Loyalty API", version="0.2.0")
app.include_router(auth.router)
app.include_router(customers.router)


@app.get("/health")
def health():
    return {"status": "ok"}