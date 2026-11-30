"""
routers/scans.py — Endpoints de scan réseau sécurisés.

POST /api/scan/run      : Lance un scan en arrière-plan (avec verrou + rate limit 429 + API key)
GET  /api/scan/history  : Historique des scans (limit borné)
GET  /api/scan/status   : Statut du scan en cours
"""
import logging
import os
import threading
import time
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models import ScanHistory
from app.schemas import ScanHistoryRead, ScanRunResponse
from app.security import require_api_key
from app.services import scanner

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/scan", tags=["Scans"])

SCAN_COOLDOWN_SECONDS: int = int(os.getenv("SCAN_COOLDOWN_SECONDS", "30"))

# Verrou thread-safe contre les lancements concurrents (TOCTOU) et le spam
_scan_lock = threading.Lock()
_scan_running: bool = False
_last_scan_finished_at: float = 0.0


def _do_scan() -> None:
    global _scan_running, _last_scan_finished_at
    db = SessionLocal()
    try:
        result = scanner.run_network_scan(db)
        logger.info(f"[Scan] Terminé : {result}")
    except Exception as e:
        logger.exception(f"[Scan] Erreur pendant le scan : {e}")
    finally:
        db.close()
        with _scan_lock:
            _scan_running = False
            _last_scan_finished_at = time.monotonic()


@router.post(
    "/run",
    response_model=ScanRunResponse,
    dependencies=[Depends(require_api_key)],
)
def run_scan(background_tasks: BackgroundTasks):
    """
    Lance un scan réseau complet en arrière-plan.
    Protégé contre la concurrence et le spam (HTTP 429 Too Many Requests).
    """
    global _scan_running

    with _scan_lock:
        if _scan_running:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Un scan réseau est déjà en cours. Veuillez patienter.",
                headers={"Retry-After": "5"},
            )

        elapsed = time.monotonic() - _last_scan_finished_at
        if _last_scan_finished_at > 0 and elapsed < SCAN_COOLDOWN_SECONDS:
            remaining = int(SCAN_COOLDOWN_SECONDS - elapsed) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Anti-spam actif : veuillez patienter {remaining}s avant un nouveau scan.",
                headers={"Retry-After": str(remaining)},
            )

        _scan_running = True

    background_tasks.add_task(_do_scan)
    logger.info("[Scan] Scan réseau lancé en arrière-plan")

    return ScanRunResponse(
        status="started",
        message="Scan réseau lancé. Les résultats seront disponibles dans quelques secondes.",
    )


@router.get("/status")
def scan_status() -> dict[str, Any]:
    """Retourne vrai si un scan est actuellement en cours."""
    with _scan_lock:
        return {"scanning": _scan_running}


@router.get("/history", response_model=list[ScanHistoryRead])
def get_scan_history(
    limit: int     = Query(20, ge=1, le=100),
    db:    Session = Depends(get_db),
):
    """Retourne les N derniers scans réseau (défaut : 20, max : 100)."""
    history = (
        db.query(ScanHistory)
        .order_by(ScanHistory.timestamp.desc())
        .limit(limit)
        .all()
    )
    return history
