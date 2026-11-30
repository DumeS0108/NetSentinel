"""
utils/oui_lookup.py — Résolution du constructeur réseau via adresse MAC (OUI).

Stratégie (par ordre de priorité) :
  1. Bibliothèque mac-vendor-lookup (base locale embarquée)
  2. Table OUI statique minimale intégrée (fallback rapide offline)
"""
import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# ─── Préfixes OUI communs (fallback offline) ──────────────────────────────────
# Format : 6 premiers caractères hex (sans séparateur, majuscules) → constructeur
_OUI_STATIC: dict[str, str] = {
    "FCAA14": "Apple",
    "A45E60": "Apple",
    "3C0754": "Apple",
    "00105A": "3Com",
    "001B63": "Apple",
    "00259C": "Apple",
    "00A040": "Apple",
    "B827EB": "Raspberry Pi Foundation",
    "DC4F22": "Raspberry Pi Foundation",
    "E45F01": "Raspberry Pi Foundation",
    "000C29": "VMware",
    "005056": "VMware",
    "0050BA": "D-Link",
    "001CF0": "D-Link",
    "14D64D": "D-Link",
    "F01FAF": "D-Link",
    "001EC0": "Cisco",
    "00000C": "Cisco",
    "1C6A7A": "Cisco",
    "78DA6E": "Cisco",
    "10BEF5": "Tp-Link",
    "50C7BF": "Tp-Link",
    "A0F3C1": "Tp-Link",
    "90F652": "Tp-Link",
    "000DB9": "Netgear",
    "20E52A": "Netgear",
    "9C3DCF": "Netgear",
    "00266C": "Samsung",
    "0025A0": "Samsung",
    "7C1C4E": "Samsung",
    "FCDB96": "Samsung",
    "98DE41": "Samsung",
    "7C2664": "Intel",
    "8C8D28": "Intel",
    "000347": "Intel",
    "90E2BA": "Intel",
    "14ABF4": "Amazon",
    "A002DC": "Amazon",
    "FC65DE": "Amazon",
    "7C61B7": "Google",
    "F4F5DB": "Google",
    "1CECE6": "Huawei",
    "1C1D67": "Huawei",
    "283CE4": "Huawei",
    "001B2F": "Hewlett-Packard",
    "3CDFEF": "Hewlett-Packard",
    "30E171": "Hewlett-Packard",
    "00212B": "Synology",
    "001132": "Synology",
    "002590": "QNAP",
    "24C9A1": "QNAP",
    "000AEB": "Axis Communications",
    "00408C": "Axis Communications",
}


def _normalize_mac(mac: str) -> str:
    """Normalise une adresse MAC en 12 hex majuscules sans séparateurs."""
    return re.sub(r"[^0-9A-Fa-f]", "", mac).upper()


def lookup_vendor(mac: str) -> str:
    """
    Résout le constructeur réseau à partir d'une adresse MAC.
    Retourne "Unknown Vendor" si introuvable.
    """
    if not mac:
        return "Unknown Vendor"

    normalized = _normalize_mac(mac)
    if len(normalized) < 6:
        return "Unknown Vendor"

    oui_prefix = normalized[:6]

    # 1. Essai avec mac-vendor-lookup
    try:
        from mac_vendor_lookup import MacLookup
        result = MacLookup().lookup(mac)
        if result:
            return result
    except Exception:
        pass  # Silently fall through to static table

    # 2. Fallback table statique
    vendor = _OUI_STATIC.get(oui_prefix)
    if vendor:
        return vendor

    # 3. Heuristique : retourne le préfixe OUI formaté
    return f"Unknown ({oui_prefix})"


def format_mac(raw_mac: str) -> str:
    """Formate une adresse MAC en notation AA:BB:CC:DD:EE:FF."""
    normalized = _normalize_mac(raw_mac)
    if len(normalized) == 12:
        return ":".join(normalized[i:i+2] for i in range(0, 12, 2))
    return raw_mac
