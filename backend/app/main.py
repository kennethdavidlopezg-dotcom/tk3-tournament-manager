import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.routers import auth, batallas, combates, informes, listas, participantes, torneos, unidades
from app.services.errores import (
    Conflicto,
    NoAutenticado,
    NoEncontrado,
    Prohibido,
    ServicioNoDisponible,
)

app = FastAPI(
    title="TK3 Tournament Manager API",
    description="API para gestión de torneos de eliminación directa (KO)",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    # Comma-separated origins; defaults to the Angular dev server
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:4200,http://127.0.0.1:4200").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Business errors raised by services -> HTTP status codes
@app.exception_handler(ValueError)
def valor_invalido(request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})

@app.exception_handler(NoEncontrado)
def no_encontrado(request: Request, exc: NoEncontrado):
    return JSONResponse(status_code=404, content={"detail": str(exc)})

@app.exception_handler(Conflicto)
def conflicto(request: Request, exc: Conflicto):
    return JSONResponse(status_code=409, content={"detail": str(exc)})

@app.exception_handler(NoAutenticado)
def no_autenticado(request: Request, exc: NoAutenticado):
    return JSONResponse(status_code=401, content={"detail": str(exc)})

@app.exception_handler(Prohibido)
def prohibido(request: Request, exc: Prohibido):
    return JSONResponse(status_code=403, content={"detail": str(exc)})

@app.exception_handler(ServicioNoDisponible)
def servicio_no_disponible(request: Request, exc: ServicioNoDisponible):
    return JSONResponse(status_code=503, content={"detail": str(exc)})

@app.exception_handler(OperationalError)
def base_datos_no_disponible(request: Request, exc: OperationalError):
    # Connection lost or server unreachable; the driver message is not exposed
    return JSONResponse(status_code=503, content={"detail": "La base de datos no está disponible; inténtalo de nuevo"})

# Include routers
app.include_router(auth.router)
app.include_router(participantes.router)
app.include_router(torneos.router)
app.include_router(combates.router)
app.include_router(informes.router)
app.include_router(unidades.router)
app.include_router(listas.router)
app.include_router(batallas.router)

@app.get("/", tags=["Health"])
def read_root():
    """Health check endpoint"""
    return {"message": "TK3 Tournament Manager API running", "version": "1.0.0"}

@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint"""
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    # .env is already loaded by app.database
    uvicorn.run(app, host=os.getenv("API_HOST", "0.0.0.0"), port=int(os.getenv("API_PORT", "8000")))
