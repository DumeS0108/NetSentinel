"""
routers/alerts.py — Endpoints de gestion des alertes.

GET   /api/alerts             : Liste filtrée des alertes
PATCH /api/alerts/{id}/resolve : Acquitter une alerte
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, AlertCategory, AlertSeverity
from app.schemas import AlertRead, AlertResolveResponse
from app.security import require_api_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("", response_model=list[AlertRead])
def list_alerts(
    severity:    Optional[AlertSeverity]  = Query(None, description="Filtrer par sévérité"),
    category:    Optional[AlertCategory]  = Query(None, description="Filtrer par catégorie"),
    resolved:    Optional[bool]           = Query(None, description="Inclure les alertes résolues"),
    limit:       int                      = Query(100,  ge=1, le=500),
    db:          Session                  = Depends(get_db),
):
    """
    Liste les alertes avec filtres optionnels.
    Par défaut : non résolues uniquement, les plus récentes en premier.
    """
    query = db.query(Alert)

    if severity is not None:
        query = query.filter(Alert.severity == severity)

    if category is not None:
        query = query.filter(Alert.category == category)

    if resolved is not None:
        query = query.filter(Alert.is_resolved == resolved)
    else:
        query = query.filter(Alert.is_resolved == False)  # noqa: E712

    alerts = (
        query
        .order_by(Alert.timestamp.desc())
        .limit(limit)
        .all()
    )
    return alerts


@router.patch(
    "/{alert_id}/resolve",
    response_model=AlertResolveResponse,
    dependencies=[Depends(require_api_key)],
)
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    """Marque une alerte comme résolue (acquittement)."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerte introuvable")

    alert.is_resolved = True
    db.commit()
    db.refresh(alert)
    logger.info(f"[Alerts] Alerte {alert_id} acquittée")
    return AlertResolveResponse(id=alert.id, is_resolved=True)


@router.get("/count")
def count_unresolved(db: Session = Depends(get_db)) -> dict:
    """Compte le nombre d'alertes non résolues (pour le badge de la sidebar)."""
    count = db.query(Alert).filter(Alert.is_resolved == False).count()  # noqa: E712
    return {"unresolved_count": count}
