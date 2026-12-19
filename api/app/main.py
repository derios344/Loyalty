from fastapi import FastAPI

from app.routers import customers

app = FastAPI(title="Loyalty API", version="0.1.0")
app.include_router(customers.router)


@app.get("/health")
def health():
    return {"status": "ok"}