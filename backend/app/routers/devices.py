"""
routers/devices.py — Endpoints de gestion des équipements réseau.

GET  /api/devices           : Liste filtrée des devices
PATCH /api/devices/{id}     : Mise à jour alias, type, trusted
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, DeviceType
from app.schemas import DeviceRead, DeviceUpdate
from app.security import require_api_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceRead])
def list_devices(
    online:  Optional[bool]       = Query(None, description="Filtrer par statut en ligne"),
    trusted: Optional[bool]       = Query(None, description="Filtrer par statut de confiance"),
    dtype:   Optional[DeviceType] = Query(None, description="Filtrer par type d'appareil"),
    search:  Optional[str]        = Query(None, max_length=100, description="Recherche dans IP, hostname, alias, MAC"),
    db:      Session              = Depends(get_db),
):
    """
    Liste tous les équipements avec filtres optionnels.
    Triés par last_seen décroissant (les plus récents en premier).
    """
    query = db.query(Device)

    if online is not None:
        query = query.filter(Device.is_online == online)

    if trusted is not None:
        query = query.filter(Device.is_trusted == trusted)

    if dtype is not None:
        query = query.filter(Device.device_type == dtype)

    if search:
        escaped = (
            search.lower()
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        term = f"%{escaped}%"
        from sqlalchemy import or_, func
        query = query.filter(
            or_(
                func.lower(Device.ip_address).like(term, escape="\\"),
                func.lower(Device.mac_address).like(term, escape="\\"),
                func.lower(Device.hostname).like(term, escape="\\"),
                func.lower(Device.custom_alias).like(term, escape="\\"),
                func.lower(Device.vendor).like(term, escape="\\"),
            )
        )

    devices = query.order_by(Device.last_seen.desc()).all()
    return devices


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, db: Session = Depends(get_db)):
    """Retourne un équipement par son ID."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Équipement introuvable")
    return device


@router.patch(
    "/{device_id}",
    response_model=DeviceRead,
    dependencies=[Depends(require_api_key)],
)
def update_device(
    device_id: int,
    payload:   DeviceUpdate,
    db:        Session = Depends(get_db),
):
    """
    Met à jour les champs éditables d'un équipement :
    - custom_alias  : surnom personnalisé
    - device_type   : type d'appareil
    - is_trusted    : marqué comme de confiance
    """
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Équipement introuvable")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(device, field, value)

    db.commit()
    db.refresh(device)
    logger.info(f"[Devices] Device {device_id} mis à jour : {update_data}")
    return device
