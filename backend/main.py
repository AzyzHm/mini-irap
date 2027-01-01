from fastapi import FastAPI

from backend.routers import admin, auth, imports, reports

app = FastAPI(title="Mini iRAP API")
app.include_router(auth.router)
app.include_router(imports.router)
app.include_router(reports.router)
app.include_router(admin.router)


@app.get("/health")
def health():
    return {"status": "ok"}