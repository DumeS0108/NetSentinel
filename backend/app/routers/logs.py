"""
routers/logs.py — Endpoints d'upload et d'analyse de fichiers logs sécurisés.

POST /api/logs/upload   : Upload et analyse d'un fichier .log / .txt (max 5 Mo, UTF-8 strict, anti-Path Traversal)
GET  /api/logs/reports  : Historique des rapports d'analyse (limit borné)
GET  /api/logs/sample   : Génère un faux auth.log d'exemple (IPs RFC 5737) pour test
"""
import logging
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LogReport
from app.schemas import LogReportRead
from app.security import require_api_key, sanitize_text
from app.services import log_analyzer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/logs", tags=["Logs"])

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads")).resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".log", ".txt"}
ALLOWED_MIME_TYPES = {
    "",
    "text/plain",
    "text/x-log",
    "application/x-log",
    "application/octet-stream",
}
MAX_FILE_SIZE_MB = max(1, min(int(os.getenv("MAX_UPLOAD_SIZE_MB", "5")), 10))
MAX_FILE_BYTES   = MAX_FILE_SIZE_MB * 1024 * 1024
READ_CHUNK_BYTES = 64 * 1024


@router.post(
    "/upload",
    response_model=LogReportRead,
    dependencies=[Depends(require_api_key)],
)
async def upload_log(
    file: UploadFile = File(...),
    db:   Session    = Depends(get_db),
):
    """
    Upload et analyse un fichier log.
    Contrôles de sécurité :
      - Extension stricte (.log, .txt)
      - Type MIME autorisé & rejet des fichiers binaires (\x00)
      - Encodage UTF-8 strict
      - Lecture par flux bornée à 5 Mo max (anti-DoS mémoire)
      - Nom de fichier disque purement aléatoire UUIDv4 (anti-Path Traversal)
    """
    raw_filename = Path(file.filename or "").name
    suffix = Path(raw_filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Extension non supportée. Formats acceptés : {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Type MIME non autorisé : {content_type}",
        )

    # Lecture par chunks pour rejeter avant de saturer la RAM (anti-DoS)
    chunks: list[bytes] = []
    total_bytes = 0
    while True:
        chunk = await file.read(READ_CHUNK_BYTES)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_FILE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Fichier trop volumineux. Taille maximale autorisée : {MAX_FILE_SIZE_MB} Mo.",
            )
        chunks.append(chunk)

    raw_bytes = b"".join(chunks)
    if total_bytes == 0:
        raise HTTPException(status_code=422, detail="Le fichier uploadé est vide.")

    if b"\x00" in raw_bytes:
        raise HTTPException(
            status_code=422,
            detail="Fichier binaire rejeté : seuls les fichiers texte UTF-8 sont autorisés.",
        )

    # Validation stricte UTF-8
    try:
        content = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=422,
            detail="Encodage non valide : le fichier log doit être encodé en UTF-8.",
        )

    # Anti-Path Traversal : nom disque généré exclusivement par UUID4
    disk_name = f"{uuid.uuid4().hex}{suffix}"
    save_path = (UPLOAD_DIR / disk_name).resolve()
    if not save_path.is_relative_to(UPLOAD_DIR):
        raise HTTPException(status_code=400, detail="Chemin de sauvegarde invalide.")

    save_path.write_text(content, encoding="utf-8")

    display_name = sanitize_text(raw_filename, max_len=120) or disk_name
    size_mb = total_bytes / (1024 * 1024)
    logger.info(f"[Logs] Upload reçu : {display_name} -> {disk_name} ({size_mb:.2f} Mo)")

    report = log_analyzer.analyze_log_file(db, content=content, filename=display_name)
    return report


@router.get("/reports", response_model=list[LogReportRead])
def list_reports(
    limit: int     = Query(20, ge=1, le=100),
    db:    Session = Depends(get_db),
):
    """Liste l'historique des rapports d'analyse (du plus récent au plus ancien)."""
    reports = (
        db.query(LogReport)
        .order_by(LogReport.uploaded_at.desc())
        .limit(limit)
        .all()
    )
    return reports


@router.get("/reports/{report_id}", response_model=LogReportRead)
def get_report(report_id: int, db: Session = Depends(get_db)):
    """Retourne un rapport d'analyse par son ID."""
    report = db.query(LogReport).filter(LogReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Rapport introuvable")
    return report


@router.get("/sample", response_class=PlainTextResponse)
def get_sample_log():
    """
    Retourne un faux fichier auth.log SSH (plages RFC 5737) avec des attaques simulées.
    Permet de tester l'analyseur immédiatement sans vrai fichier log.
    """
    sample = _generate_sample_auth_log()
    return PlainTextResponse(content=sample, media_type="text/plain; charset=utf-8")


# ═══════════════════════════════════════════════════════════════════════════════
# Générateur de log d'exemple (IPs fictives RFC 5737 uniquement)
# ═══════════════════════════════════════════════════════════════════════════════

def _generate_sample_auth_log() -> str:
    """Génère un auth.log SSH réaliste avec plusieurs attaquants fictifs (RFC 5737)."""
    return """\
Nov 30 02:00:01 srv01 sshd[1001]: Server listening on 0.0.0.0 port 22.
Nov 30 02:00:01 srv01 sshd[1001]: Server listening on :: port 22.
Nov 30 02:01:14 srv01 sshd[1042]: Connection from 203.0.113.42 port 54321
Nov 30 02:01:15 srv01 sshd[1042]: Failed password for root from 203.0.113.42 port 54321 ssh2
Nov 30 02:01:16 srv01 sshd[1042]: Failed password for root from 203.0.113.42 port 54322 ssh2
Nov 30 02:01:17 srv01 sshd[1042]: Failed password for admin from 203.0.113.42 port 54323 ssh2
Nov 30 02:01:18 srv01 sshd[1042]: Invalid user postgres from 203.0.113.42 port 54324
Nov 30 02:01:19 srv01 sshd[1042]: Failed password for postgres from 203.0.113.42 port 54325 ssh2
Nov 30 02:01:20 srv01 sshd[1042]: Failed password for ubuntu from 203.0.113.42 port 54326 ssh2
Nov 30 02:01:21 srv01 sshd[1042]: Failed password for pi from 203.0.113.42 port 54327 ssh2
Nov 30 02:01:22 srv01 sshd[1042]: Failed password for oracle from 203.0.113.42 port 54328 ssh2
Nov 30 02:01:23 srv01 sshd[1042]: Failed password for test from 203.0.113.42 port 54329 ssh2
Nov 30 02:01:24 srv01 sshd[1042]: Failed password for user from 203.0.113.42 port 54330 ssh2
Nov 30 02:01:25 srv01 sshd[1042]: Failed password for guest from 203.0.113.42 port 54331 ssh2
Nov 30 02:01:50 srv01 sshd[1050]: Connection from 198.51.100.17 port 44444
Nov 30 02:01:51 srv01 sshd[1050]: Failed password for root from 198.51.100.17 port 44444 ssh2
Nov 30 02:01:52 srv01 sshd[1050]: Failed password for admin from 198.51.100.17 port 44445 ssh2
Nov 30 02:01:53 srv01 sshd[1050]: Invalid user ftp from 198.51.100.17 port 44446
Nov 30 02:01:54 srv01 sshd[1050]: Failed password for ftp from 198.51.100.17 port 44447 ssh2
Nov 30 02:01:55 srv01 sshd[1050]: Failed password for www-data from 198.51.100.17 port 44448 ssh2
Nov 30 02:01:56 srv01 sshd[1050]: Failed password for user from 198.51.100.17 port 44449 ssh2
Nov 30 02:02:10 srv01 sshd[1060]: pam_unix(sshd:auth): authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=192.0.2.88 user=root
Nov 30 02:02:11 srv01 sshd[1060]: Failed password for root from 192.0.2.88 port 33210 ssh2
Nov 30 02:02:12 srv01 sshd[1060]: Failed password for root from 192.0.2.88 port 33211 ssh2
Nov 30 02:02:30 srv01 sshd[1070]: Accepted password for alice from 192.168.1.50 port 12345 ssh2
Nov 30 02:02:30 srv01 sshd[1070]: pam_unix(sshd:session): session opened for user alice
Nov 30 02:03:00 srv01 sshd[1080]: Connection from 198.51.100.99 port 60001
Nov 30 02:03:01 srv01 sshd[1080]: Failed password for root from 198.51.100.99 port 60001 ssh2
Nov 30 02:03:02 srv01 sshd[1080]: Failed password for root from 198.51.100.99 port 60002 ssh2
Nov 30 02:03:03 srv01 sshd[1080]: Invalid user nagios from 198.51.100.99 port 60003
Nov 30 02:03:04 srv01 sshd[1080]: Failed password for nagios from 198.51.100.99 port 60004 ssh2
Nov 30 02:03:05 srv01 sshd[1080]: Failed password for ftpuser from 198.51.100.99 port 60005 ssh2
Nov 30 02:03:06 srv01 sshd[1080]: Failed password for backup from 198.51.100.99 port 60006 ssh2
Nov 30 02:03:07 srv01 sshd[1080]: Failed password for deploy from 198.51.100.99 port 60007 ssh2
Nov 30 02:03:30 srv01 kernel: [UFW BLOCK] IN=eth0 OUT= MAC=... SRC=203.0.113.99 DST=10.0.0.1 LEN=60 TOS=0x00 TTL=49 ID=12345 PROTO=TCP DPT=22
Nov 30 02:03:31 srv01 kernel: [UFW BLOCK] IN=eth0 OUT= MAC=... SRC=203.0.113.99 DST=10.0.0.1 LEN=60 TOS=0x00 TTL=49 ID=12346 PROTO=TCP DPT=3389
Nov 30 02:03:40 srv01 sshd[1090]: error: maximum authentication attempts exceeded for root from 203.0.113.42
Nov 30 02:04:00 srv01 kernel: segfault at 0 ip 00007f3d4c1f2a3b sp 00007ffd12345678 error 4 in libssl.so.1.1
Nov 30 02:04:01 srv01 kernel: CRITICAL: kernel: Out of memory: Kill process 2341 (java) score 500 or sacrifice child
Nov 30 02:04:05 srv01 sshd[1100]: pam_unix(sshd:auth): authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=198.51.100.99 user=root
Nov 30 02:05:00 srv01 sshd[1110]: Failed password for root from 203.0.113.42 port 55000 ssh2
Nov 30 02:05:01 srv01 sshd[1110]: Failed password for root from 203.0.113.42 port 55001 ssh2
Nov 30 02:05:30 srv01 sshd[1120]: Disconnecting invalid user postgres 203.0.113.42 port 55100: Too many authentication failures
Nov 30 02:06:00 srv01 sshd[1130]: Accepted publickey for bob from 192.168.1.75 port 54890 ssh2: RSA SHA256:xxxx
Nov 30 02:06:01 srv01 sshd[1130]: pam_unix(sshd:session): session opened for user bob
Nov 30 02:06:30 srv01 sudo[2001]: alice : TTY=pts/0 ; PWD=/home/alice ; USER=root ; COMMAND=/usr/bin/apt update
Nov 30 02:07:00 srv01 sshd[1140]: Failed password for invalid user hadoop from 198.51.100.17 port 44500 ssh2
Nov 30 02:07:01 srv01 sshd[1140]: Failed password for invalid user elastic from 198.51.100.17 port 44501 ssh2
Nov 30 02:07:02 srv01 sshd[1140]: Failed password for invalid user redis from 198.51.100.17 port 44502 ssh2
Nov 30 02:08:00 srv01 sshd[1150]: error: Received disconnect from 198.51.100.99 port 60100:11: Bye Bye
Nov 30 02:09:00 srv01 sshd[1160]: Failed password for root from 203.0.113.42 port 56000 ssh2
Nov 30 02:09:01 srv01 sshd[1160]: Failed password for root from 203.0.113.42 port 56001 ssh2
Nov 30 02:09:02 srv01 sshd[1160]: Failed password for root from 203.0.113.42 port 56002 ssh2
Nov 30 02:10:00 srv01 sshd[1170]: Connection closed by 192.168.1.50 port 12345 [preauth]
Nov 30 02:11:00 srv01 systemd[1]: CRITICAL: systemd: Failed to start Nginx HTTP Server.
Nov 30 02:11:01 srv01 systemd[1]: ERROR: nginx.service: Failed with result exit-code.
"""
