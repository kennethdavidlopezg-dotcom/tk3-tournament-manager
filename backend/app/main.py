from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import participantes

app = FastAPI(
    title="TK3 Tournament Manager API",
    description="API para gestión de torneos de eliminación directa (KO)",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],  # Angular dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(participantes.router)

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
    uvicorn.run(app, host="0.0.0.0", port=8000)