from fastapi import FastAPI

from backend.routers import auth

app = FastAPI(title="Mini iRAP API")
app.include_router(auth.router)


@app.get("/health")
def health():
    return {"status": "ok"}