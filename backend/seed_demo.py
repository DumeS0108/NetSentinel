"""
seed_demo.py — Peuplage de la base NetSentinel avec des données réalistes.

Usage :
    cd backend
    python seed_demo.py

Ce script :
  1. Recrée les tables (drop + create)
  2. Insère des équipements réseau réalistes
  3. Insère un historique de scans
  4. Insère des alertes de sécurité variées
  5. Génère un rapport d'analyse de log
  6. Crée le fichier sample_auth.log à la racine du projet
"""
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Ajouter le dossier backend au path pour les imports
sys.path.insert(0, str(Path(__file__).parent))

from app.database import Base, SessionLocal, engine
from app.models import (
    Alert, AlertCategory, AlertSeverity,
    Device, DeviceType, LogReport, ScanHistory,
)

# ═══════════════════════════════════════════════════════════════════════════════
# Données de démonstration
# ═══════════════════════════════════════════════════════════════════════════════

NOW = datetime.utcnow()

DEMO_DEVICES = [
    {
        "mac_address": "C4:85:08:1A:2B:3C",
        "ip_address":  "192.168.1.1",
        "hostname":    "livebox.home",
        "vendor":      "Orange SA",
        "custom_alias":"Box Internet",
        "device_type": DeviceType.router,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [53, 80, 443, 1900],
        "first_seen":  NOW - timedelta(days=90),
        "last_seen":   NOW - timedelta(minutes=2),
    },
    {
        "mac_address": "A4:C3:F0:12:34:56",
        "ip_address":  "192.168.1.10",
        "hostname":    "DESKTOP-ALICE",
        "vendor":      "Intel Corporate",
        "custom_alias":"PC Bureau Alice",
        "device_type": DeviceType.pc,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [80, 139, 445, 3389],
        "first_seen":  NOW - timedelta(days=60),
        "last_seen":   NOW - timedelta(minutes=5),
    },
    {
        "mac_address": "78:4F:43:AB:CD:EF",
        "ip_address":  "192.168.1.11",
        "hostname":    "macbook-bob.local",
        "vendor":      "Apple, Inc.",
        "custom_alias":"MacBook Bob",
        "device_type": DeviceType.pc,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [22, 443],
        "first_seen":  NOW - timedelta(days=45),
        "last_seen":   NOW - timedelta(minutes=1),
    },
    {
        "mac_address": "B8:27:EB:FF:12:34",
        "ip_address":  "192.168.1.20",
        "hostname":    "raspberry-nas",
        "vendor":      "Raspberry Pi Foundation",
        "custom_alias":"NAS Raspberry Pi",
        "device_type": DeviceType.iot,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [22, 80, 139, 445, 8080],
        "first_seen":  NOW - timedelta(days=120),
        "last_seen":   NOW - timedelta(minutes=3),
    },
    {
        "mac_address": "50:C7:BF:88:77:66",
        "ip_address":  "192.168.1.30",
        "hostname":    "TP-Link_Extender",
        "vendor":      "Tp-Link Technologies",
        "custom_alias":"Répéteur WiFi",
        "device_type": DeviceType.router,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [80, 443],
        "first_seen":  NOW - timedelta(days=180),
        "last_seen":   NOW - timedelta(minutes=10),
    },
    {
        "mac_address": "98:DE:41:55:44:33",
        "ip_address":  "192.168.1.40",
        "hostname":    "Galaxy-S22",
        "vendor":      "Samsung Electronics",
        "custom_alias":"Téléphone Alice",
        "device_type": DeviceType.mobile,
        "is_trusted":  True,
        "is_online":   False,
        "open_ports":  [],
        "first_seen":  NOW - timedelta(days=30),
        "last_seen":   NOW - timedelta(hours=3),
    },
    {
        "mac_address": "A0:02:DC:99:88:77",
        "ip_address":  "192.168.1.50",
        "hostname":    None,
        "vendor":      "Amazon Technologies",
        "custom_alias":"Echo Dot",
        "device_type": DeviceType.iot,
        "is_trusted":  False,
        "is_online":   True,
        "open_ports":  [443],
        "first_seen":  NOW - timedelta(days=5),
        "last_seen":   NOW - timedelta(minutes=15),
    },
    {
        "mac_address": "1C:6A:7A:33:22:11",
        "ip_address":  "192.168.1.60",
        "hostname":    "CISCO-AP",
        "vendor":      "Cisco Systems",
        "custom_alias":"Point d'accès WiFi",
        "device_type": DeviceType.router,
        "is_trusted":  True,
        "is_online":   True,
        "open_ports":  [22, 80, 443],
        "first_seen":  NOW - timedelta(days=200),
        "last_seen":   NOW - timedelta(minutes=1),
    },
    {
        "mac_address": "00:1B:63:AA:BB:CC",
        "ip_address":  "192.168.1.70",
        "hostname":    None,
        "vendor":      "Apple, Inc.",
        "custom_alias":"iPad Salon",
        "device_type": DeviceType.mobile,
        "is_trusted":  False,
        "is_online":   True,
        "open_ports":  [],
        "first_seen":  NOW - timedelta(days=1),
        "last_seen":   NOW - timedelta(minutes=20),
    },
    {
        "mac_address": "30:E1:71:DD:EE:FF",
        "ip_address":  "192.168.1.80",
        "hostname":    "HP-LaserJet-Pro",
        "vendor":      "Hewlett-Packard",
        "custom_alias":"Imprimante Bureau",
        "device_type": DeviceType.printer,
        "is_trusted":  True,
        "is_online":   False,
        "open_ports":  [80, 443, 9100],
        "first_seen":  NOW - timedelta(days=365),
        "last_seen":   NOW - timedelta(hours=8),
    },
    # Appareil non fiable, inconnu
    {
        "mac_address": "AA:BB:CC:00:11:22",
        "ip_address":  "192.168.1.111",
        "hostname":    None,
        "vendor":      "Unknown (AABBCC)",
        "custom_alias": None,
        "device_type": DeviceType.unknown,
        "is_trusted":  False,
        "is_online":   True,
        "open_ports":  [22, 23, 3389],
        "first_seen":  NOW - timedelta(hours=1),
        "last_seen":   NOW - timedelta(minutes=5),
    },
]

DEMO_SCAN_HISTORY = [
    {"subnet": "192.168.1.0/24", "total_hosts_up": 9,  "duration_seconds": 12.4,  "delta": timedelta(hours=0)},
    {"subnet": "192.168.1.0/24", "total_hosts_up": 8,  "duration_seconds": 11.7,  "delta": timedelta(hours=1)},
    {"subnet": "192.168.1.0/24", "total_hosts_up": 10, "duration_seconds": 13.1,  "delta": timedelta(hours=3)},
    {"subnet": "192.168.1.0/24", "total_hosts_up": 7,  "duration_seconds": 10.8,  "delta": timedelta(hours=6)},
    {"subnet": "192.168.1.0/24", "total_hosts_up": 11, "duration_seconds": 14.2,  "delta": timedelta(hours=12)},
]

DEMO_ALERTS = [
    {
        "severity":    AlertSeverity.CRITICAL,
        "category":    AlertCategory.LOG_BRUTEFORCE,
        "title":       "Attaque brute-force SSH détectée : 203.0.113.42",
        "description": "L'IP 203.0.113.42 a tenté 23 connexions SSH échouées en 10 minutes.",
        "source_ip":   "203.0.113.42",
        "is_resolved": False,
        "delta":       timedelta(hours=2),
    },
    {
        "severity":    AlertSeverity.CRITICAL,
        "category":    AlertCategory.PORT_CHANGE,
        "title":       "Port RDP (3389) ouvert sur 192.168.1.111",
        "description": "Un port RDP sensible a été détecté sur un équipement non identifié.",
        "source_ip":   "192.168.1.111",
        "is_resolved": False,
        "delta":       timedelta(hours=1),
    },
    {
        "severity":    AlertSeverity.WARNING,
        "category":    AlertCategory.NEW_DEVICE,
        "title":       "Nouvel équipement : 192.168.1.111",
        "description": "Un équipement avec l'adresse MAC AA:BB:CC:00:11:22 est apparu sur le réseau.",
        "source_ip":   "192.168.1.111",
        "is_resolved": False,
        "delta":       timedelta(hours=1, minutes=5),
    },
    {
        "severity":    AlertSeverity.CRITICAL,
        "category":    AlertCategory.LOG_BRUTEFORCE,
        "title":       "Attaque brute-force SSH détectée : 198.51.100.99",
        "description": "L'IP 198.51.100.99 a tenté 7 connexions SSH échouées.",
        "source_ip":   "198.51.100.99",
        "is_resolved": False,
        "delta":       timedelta(hours=3),
    },
    {
        "severity":    AlertSeverity.INFO,
        "category":    AlertCategory.DEVICE_OFFLINE,
        "title":       "Équipement de confiance hors ligne : HP-LaserJet-Pro",
        "description": "L'imprimante de confiance n'a pas répondu lors du dernier scan.",
        "source_ip":   "192.168.1.80",
        "is_resolved": True,
        "delta":       timedelta(hours=8),
    },
    {
        "severity":    AlertSeverity.WARNING,
        "category":    AlertCategory.LOG_ERROR,
        "title":       "3 erreurs critiques dans auth.log",
        "description": "Le fichier auth.log contient des erreurs système critiques (kernel, OOM).",
        "source_ip":   None,
        "is_resolved": True,
        "delta":       timedelta(hours=2, minutes=30),
    },
    {
        "severity":    AlertSeverity.CRITICAL,
        "category":    AlertCategory.LOG_BRUTEFORCE,
        "title":       "Attaque brute-force SSH détectée : 198.51.100.17",
        "description": "L'IP 198.51.100.17 a tenté 9 connexions SSH échouées.",
        "source_ip":   "198.51.100.17",
        "is_resolved": False,
        "delta":       timedelta(hours=4),
    },
    {
        "severity":    AlertSeverity.WARNING,
        "category":    AlertCategory.PORT_CHANGE,
        "title":       "Port Telnet (23) ouvert sur 192.168.1.111",
        "description": "Le port Telnet (non chiffré) est ouvert sur un équipement non identifié.",
        "source_ip":   "192.168.1.111",
        "is_resolved": False,
        "delta":       timedelta(hours=1, minutes=10),
    },
]

DEMO_LOG_REPORT = {
    "filename":               "auth.log",
    "total_lines":            62,
    "failed_logins_count":    35,
    "critical_errors_count":  3,
    "top_attacker_ips": [
        {"ip": "203.0.113.42",  "count": 15},
        {"ip": "198.51.100.99", "count": 7},
        {"ip": "198.51.100.17", "count": 9},
        {"ip": "192.0.2.88",    "count": 2},
        {"ip": "203.0.113.99",  "count": 2},
    ],
    "parsed_events": [
        {"event_type": "FAILED_LOGIN",    "ip": "203.0.113.42",  "raw_ts": "Nov 30 02:01:15", "line": "Failed password for root from 203.0.113.42 port 54321 ssh2"},
        {"event_type": "FAILED_LOGIN",    "ip": "198.51.100.17", "raw_ts": "Nov 30 02:01:51", "line": "Failed password for root from 198.51.100.17 port 44444 ssh2"},
        {"event_type": "FIREWALL_BLOCK",  "ip": "203.0.113.99",  "raw_ts": "Nov 30 02:03:30", "line": "[UFW BLOCK] IN=eth0 SRC=203.0.113.99 DPT=22"},
        {"event_type": "CRITICAL_ERROR",  "ip": None,            "raw_ts": "Nov 30 02:04:00", "line": "kernel: segfault at 0 ip 00007f3d4c1f2a3b sp 00007ffd12345678 error 4"},
        {"event_type": "CRITICAL_ERROR",  "ip": None,            "raw_ts": "Nov 30 02:04:01", "line": "CRITICAL: Out of memory: Kill process 2341 (java) score 500"},
        {"event_type": "FAILED_LOGIN",    "ip": "198.51.100.99", "raw_ts": "Nov 30 02:03:01", "line": "Failed password for root from 198.51.100.99 port 60001 ssh2"},
    ],
}


# ═══════════════════════════════════════════════════════════════════════════════
# Script principal
# ═══════════════════════════════════════════════════════════════════════════════

def seed():
    print("─" * 60)
    print("  NetSentinel — Peuplage de la base de données")
    print("─" * 60)

    # 1. Réinitialisation
    print("\n[1/5] Recréation des tables...")
    from app import models  # noqa: F401 — enregistre les modèles sur Base.metadata
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("      ✓ Tables recréées")

    db = SessionLocal()
    try:
        # 2. Équipements
        print("\n[2/5] Insertion des équipements...")
        for d in DEMO_DEVICES:
            device = Device(**d)
            db.add(device)
        db.commit()
        print(f"      ✓ {len(DEMO_DEVICES)} équipements insérés")

        # 3. Historique des scans
        print("\n[3/5] Insertion de l'historique des scans...")
        for s in DEMO_SCAN_HISTORY:
            scan = ScanHistory(
                timestamp        = NOW - s["delta"],
                subnet           = s["subnet"],
                total_hosts_up   = s["total_hosts_up"],
                duration_seconds = s["duration_seconds"],
                raw_summary      = {"hosts": []},
            )
            db.add(scan)
        db.commit()
        print(f"      ✓ {len(DEMO_SCAN_HISTORY)} scans insérés")

        # 4. Alertes
        print("\n[4/5] Insertion des alertes...")
        for a in DEMO_ALERTS:
            alert = Alert(
                timestamp   = NOW - a["delta"],
                severity    = a["severity"],
                category    = a["category"],
                title       = a["title"],
                description = a["description"],
                source_ip   = a["source_ip"],
                is_resolved = a["is_resolved"],
            )
            db.add(alert)
        db.commit()
        print(f"      ✓ {len(DEMO_ALERTS)} alertes insérées")

        # 5. Rapport de log
        print("\n[5/5] Insertion du rapport d'analyse de log...")
        report = LogReport(
            uploaded_at           = NOW - timedelta(hours=2),
            **{k: v for k, v in DEMO_LOG_REPORT.items()},
        )
        db.add(report)
        db.commit()
        print("      ✓ Rapport d'analyse inséré")

    finally:
        db.close()

    # 6. Génération du sample_auth.log
    _write_sample_log()

    print("\n" + "─" * 60)
    print("  ✅ Peuplage terminé avec succès !")
    print("     Lance le backend : uvicorn app.main:app --reload")
    print("─" * 60 + "\n")


def _write_sample_log():
    """Génère le fichier sample_auth.log à la racine du projet."""
    root = Path(__file__).parent.parent
    path = root / "sample_auth.log"

    content = """\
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
Nov 30 02:01:26 srv01 sshd[1042]: Failed password for deploy from 203.0.113.42 port 54332 ssh2
Nov 30 02:01:27 srv01 sshd[1042]: Failed password for ftpuser from 203.0.113.42 port 54333 ssh2
Nov 30 02:01:28 srv01 sshd[1042]: Failed password for backup from 203.0.113.42 port 54334 ssh2
Nov 30 02:01:50 srv01 sshd[1050]: Connection from 198.51.100.17 port 44444
Nov 30 02:01:51 srv01 sshd[1050]: Failed password for root from 198.51.100.17 port 44444 ssh2
Nov 30 02:01:52 srv01 sshd[1050]: Failed password for admin from 198.51.100.17 port 44445 ssh2
Nov 30 02:01:53 srv01 sshd[1050]: Invalid user ftp from 198.51.100.17 port 44446
Nov 30 02:01:54 srv01 sshd[1050]: Failed password for ftp from 198.51.100.17 port 44447 ssh2
Nov 30 02:01:55 srv01 sshd[1050]: Failed password for www-data from 198.51.100.17 port 44448 ssh2
Nov 30 02:01:56 srv01 sshd[1050]: Failed password for user from 198.51.100.17 port 44449 ssh2
Nov 30 02:01:57 srv01 sshd[1050]: Failed password for hadoop from 198.51.100.17 port 44450 ssh2
Nov 30 02:01:58 srv01 sshd[1050]: Failed password for elastic from 198.51.100.17 port 44451 ssh2
Nov 30 02:01:59 srv01 sshd[1050]: Failed password for redis from 198.51.100.17 port 44452 ssh2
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
Nov 30 02:03:30 srv01 kernel: [UFW BLOCK] IN=eth0 OUT= MAC=00:11:22:33:44:55 SRC=203.0.113.99 DST=10.0.0.1 LEN=60 PROTO=TCP DPT=22
Nov 30 02:03:31 srv01 kernel: [UFW BLOCK] IN=eth0 OUT= MAC=00:11:22:33:44:55 SRC=203.0.113.99 DST=10.0.0.1 LEN=60 PROTO=TCP DPT=3389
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
Nov 30 02:12:00 srv01 sshd[1200]: Failed password for root from 192.0.2.88 port 33220 ssh2
Nov 30 02:12:01 srv01 sshd[1200]: Failed password for root from 192.0.2.88 port 33221 ssh2
Nov 30 02:12:02 srv01 sshd[1200]: Failed password for root from 192.0.2.88 port 33222 ssh2
Nov 30 02:12:03 srv01 sshd[1200]: Failed password for root from 192.0.2.88 port 33223 ssh2
Nov 30 02:12:04 srv01 sshd[1200]: Failed password for root from 192.0.2.88 port 33224 ssh2
Nov 30 02:13:00 srv01 sshd[1210]: Accepted password for charlie from 192.168.1.90 port 11111 ssh2
"""

    path.write_text(content, encoding="utf-8")
    print(f"      ✓ sample_auth.log généré dans : {path}")


if __name__ == "__main__":
    seed()
