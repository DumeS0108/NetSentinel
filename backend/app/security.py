"""
security.py — Helpers de sécurité transverses pour NetSentinel.

Responsabilités :
  - Lecture sécurisée de la configuration (CORS, DEBUG, clé API)
  - Authentification par clé API locale (header X-API-Key)
  - Assainissement des chaînes affichées (caractères de contrôle / BiDi)
"""
import hmac
import logging
import os
import re
from typing import Optional

from fastapi import Header, HTTPException, status

logger = logging.getLogger("netsentinel.security")

# ─── Configuration sécurité ───────────────────────────────────────────────────

def is_debug_mode() -> bool:
    return os.getenv("DEBUG", "false").strip().lower() == "true"


def get_allowed_origins() -> list[str]:
    raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    # Refuse le wildcard "*" si configuré par erreur
    return [o for o in origins if o != "*"] or [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def get_api_secret_key() -> str:
    return os.getenv("API_SECRET_KEY", "").strip()


def is_api_key_required() -> bool:
    return os.getenv("REQUIRE_API_KEY", "false").strip().lower() == "true"


# ─── Dépendance FastAPI : protection par clé API ──────────────────────────────

def require_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> None:
    """
    Vérifie le header X-API-Key sur les routes sensibles (scan, upload, PATCH).
    - Si API_SECRET_KEY est définie : validation stricte en temps constant.
    - Si REQUIRE_API_KEY=true mais API_SECRET_KEY vide : fail-closed (503).
    - Sinon (mode démo local sans clé configurée) : accès local autorisé.
    """
    expected = get_api_secret_key()

    if not expected:
        if is_api_key_required():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="API_SECRET_KEY manquante alors que REQUIRE_API_KEY=true.",
            )
        return

    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Header X-API-Key requis.",
        )

    if not hmac.compare_digest(x_api_key.encode("utf-8"), expected.encode("utf-8")):
        logger.warning("[Security] Tentative d'accès avec clé X-API-Key invalide.")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Clé API invalide.",
        )


# ─── Assainissement de texte ──────────────────────────────────────────────────

# Caractères de contrôle ASCII (hors espace) + overrides Unicode BiDi (RLO, etc.)
_RE_UNSAFE_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")


def sanitize_text(value: Optional[str], max_len: int = 255) -> Optional[str]:
    """
    Supprime les caractères de contrôle et BiDi dangereux, puis tronque.
    Protège contre le log forging et l'usurpation visuelle d'extension/texte.
    """
    if value is None:
        return None
    cleaned = _RE_UNSAFE_CHARS.sub("", value).strip()
    return cleaned[:max_len]
