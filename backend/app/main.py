"""
main.py — Point d'entrée FastAPI durci de NetSentinel.

Mesures de sécurité :
  - CORS restreint aux origines locales autorisées (ALLOWED_ORIGINS)
  - Middleware de headers de sécurité HTTP (nosniff, X-Frame-Options, CSP, Referrer-Policy)
  - Docs Swagger/ReDoc désactivées par défaut hors mode DEBUG
  - Masquage des stack traces et messages d'exception internes lorsque DEBUG=false
  - Avertissement au démarrage si API_SECRET_KEY n'est pas configurée
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from app.security import (  # noqa: E402
    get_allowed_origins,
    get_api_secret_key,
    is_debug_mode,
)

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level   = logging.INFO,
    format  = "%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt = "%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("netsentinel")

IS_DEBUG = is_debug_mode()


# ─── Lifespan : initialisation au démarrage ───────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("═══ NetSentinel démarrage ═══")
    from app.database import init_db
    init_db()
    logger.info("Base de données initialisée.")
    if not get_api_secret_key():
        logger.warning(
            "[Security] API_SECRET_KEY non définie : les routes d'écriture "
            "acceptent les appels locaux sans X-API-Key. Définissez API_SECRET_KEY dans .env."
        )
    else:
        logger.info("[Security] Protection X-API-Key active sur les routes sensibles.")
    yield
    logger.info("═══ NetSentinel arrêt ═══")


# ─── Application FastAPI ──────────────────────────────────────────────────────
app = FastAPI(
    title       = "NetSentinel API",
    description = "Plateforme locale de supervision réseau, détection d'intrusions et analyse de logs.",
    version     = "1.0.0",
    docs_url    = "/api/docs" if IS_DEBUG else None,
    redoc_url   = "/api/redoc" if IS_DEBUG else None,
    openapi_url = "/api/openapi.json" if IS_DEBUG else None,
    lifespan    = lifespan,
)


# ─── Middleware : Headers de sécurité HTTP ────────────────────────────────────
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Cache-Control"] = "no-store"

    # CSP stricte sur l'API (assouplie uniquement pour Swagger/ReDoc en mode DEBUG)
    if IS_DEBUG and request.url.path in ("/api/docs", "/api/redoc"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self' https://cdn.jsdelivr.net; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "frame-ancestors 'none'"
        )
    else:
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
    return response


# ─── CORS restreint ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = get_allowed_origins(),
    allow_credentials = False,
    allow_methods     = ["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers     = ["Content-Type", "X-API-Key"],
)


# ─── Gestionnaire d'erreurs global (masqué en production) ─────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Erreur non gérée sur {request.url.path}: {exc}")
    if IS_DEBUG:
        content = {
            "error":  "Erreur interne du serveur",
            "detail": str(exc),
            "path":   request.url.path,
        }
    else:
        content = {
            "error": "Erreur interne du serveur",
        }
    return JSONResponse(status_code=500, content=content)


# ─── Enregistrement des routers ───────────────────────────────────────────────
from app.routers import alerts, devices, logs, scans, stats  # noqa: E402

app.include_router(devices.router)
app.include_router(scans.router)
app.include_router(alerts.router)
app.include_router(logs.router)
app.include_router(stats.router)


# ─── Route de santé ───────────────────────────────────────────────────────────
@app.get("/api/health", tags=["System"])
def health_check():
    """Vérifie que l'API est opérationnelle."""
    return {
        "status":  "ok",
        "service": "NetSentinel",
        "version": "1.0.0",
    }


# ─── Lancement direct ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host    = os.getenv("HOST", "127.0.0.1"),
        port    = int(os.getenv("PORT", "8000")),
        reload  = IS_DEBUG,
        workers = 1,  # SQLite ne supporte pas plusieurs workers sans WAL+lock
    )
