"""
utils/network.py — Réseau : détection de l'interface active et du sous-réseau local.

Sécurité :
  - Validation stricte IPv4 via ipaddress
  - Restriction aux plages privées locales uniquement (is_private, anti-SSRF / anti-scan externe)
  - Limitation de la taille du sous-réseau (/22 minimum, max 1022 hôtes)
  - Appels subprocess strictement sans shell (shell=False) et avec IP validée
"""
import ipaddress
import logging
import platform
import socket
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)

MIN_ALLOWED_PREFIX_LEN = 22  # /22 = 1022 hôtes max


def validate_private_ip(ip: str) -> ipaddress.IPv4Address:
    """
    Valide qu'une chaîne est une adresse IPv4 privée routable en LAN.
    Lève ValueError si l'IP est invalide, publique, loopback, link-local ou multicast.
    """
    addr = ipaddress.IPv4Address(str(ip).strip())
    if (
        not addr.is_private
        or addr.is_global
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    ):
        raise ValueError(f"Adresse IP non autorisée pour le scan LAN : {addr}")
    return addr


def validate_private_subnet(
    subnet_cidr: str,
    min_prefix_len: int = MIN_ALLOWED_PREFIX_LEN,
) -> ipaddress.IPv4Network:
    """
    Valide qu'un sous-réseau est une plage privée locale et de taille bornée.
    Lève ValueError si le sous-réseau est public ou trop large (anti-SSRF / anti-DoS).
    """
    network = ipaddress.IPv4Network(str(subnet_cidr).strip(), strict=False)
    if (
        not network.is_private
        or network.is_global
        or network.is_loopback
        or network.is_link_local
        or network.is_multicast
        or network.is_reserved
        or network.is_unspecified
    ):
        raise ValueError(f"Sous-réseau hors plage privée locale interdit : {network}")

    if network.prefixlen < min_prefix_len:
        raise ValueError(
            f"Sous-réseau {network} trop large (minimum /{min_prefix_len} autorisé)."
        )

    return network


def get_local_ip() -> Optional[str]:
    """
    Retourne l'adresse IP locale principale (interface LAN active).
    Utilise une connexion UDP locale (sans envoi de paquets) pour déterminer
    l'interface par défaut, puis vérifie qu'elle est privée.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(2)
            s.connect(("10.255.255.254", 1))
            candidate = s.getsockname()[0]
            validate_private_ip(candidate)
            return candidate
    except Exception:
        # Fallback : résolution du hostname local
        try:
            candidate = socket.gethostbyname(socket.gethostname())
            validate_private_ip(candidate)
            return candidate
        except Exception:
            return None


def get_subnet_cidr(local_ip: str) -> Optional[str]:
    """
    Déduit un sous-réseau privé borné à partir de l'IP locale.
    Essaie d'abord netifaces, puis heuristique /24.
    """
    try:
        addr = validate_private_ip(local_ip)
    except ValueError as e:
        logger.warning(f"[Network] {e}")
        return None

    # Essai 1: netifaces
    try:
        import netifaces
        for iface in netifaces.interfaces():
            addrs = netifaces.ifaddresses(iface)
            if netifaces.AF_INET in addrs:
                for entry in addrs[netifaces.AF_INET]:
                    if entry.get("addr") == str(addr):
                        netmask = entry.get("netmask", "255.255.255.0")
                        network = ipaddress.IPv4Network(
                            f"{addr}/{netmask}", strict=False
                        )
                        if network.prefixlen < MIN_ALLOWED_PREFIX_LEN:
                            narrowed = ipaddress.IPv4Network(f"{addr}/24", strict=False)
                            logger.warning(
                                f"[Network] Masque {network} trop large, réduction à {narrowed}"
                            )
                            return str(narrowed)
                        validate_private_subnet(str(network))
                        return str(network)
    except Exception as e:
        logger.debug(f"netifaces fallback: {e}")

    # Essai 2: heuristique /24 sur IP privée validée
    try:
        network = validate_private_subnet(f"{addr}/24")
        return str(network)
    except ValueError:
        return None


def detect_network() -> dict:
    """
    Retourne un dict avec :
      - local_ip : IP locale privée
      - subnet   : CIDR privé borné (ex: "192.168.1.0/24")
      - platform : "windows" ou "linux"
    """
    local_ip = get_local_ip()
    subnet   = get_subnet_cidr(local_ip) if local_ip else None

    return {
        "local_ip": local_ip,
        "subnet":   subnet,
        "platform": platform.system().lower(),
    }


def ping_host(ip: str, timeout: float = 1.0) -> bool:
    """
    Ping un hôte privé avec subprocess (shell=False, IP strictement validée).
    Retourne True si l'hôte répond.
    """
    try:
        addr = validate_private_ip(ip)
    except ValueError:
        return False

    safe_timeout = max(0.2, min(float(timeout), 5.0))
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(int(safe_timeout * 1000)), str(addr)]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(safe_timeout))), str(addr)]

    try:
        result = subprocess.run(
            cmd,
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=safe_timeout + 1.5,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return False


def is_valid_ip(ip: str) -> bool:
    """Vérifie si une chaîne est une adresse IPv4 privée valide."""
    try:
        validate_private_ip(ip)
        return True
    except ValueError:
        return False


def expand_subnet(subnet_cidr: str) -> list[str]:
    """
    Retourne la liste des hôtes d'un sous-réseau privé borné (/22 ou plus petit).
    Retourne [] si le sous-réseau est invalide, public ou trop grand.
    """
    try:
        network = validate_private_subnet(subnet_cidr)
        return [str(h) for h in network.hosts()]
    except ValueError as e:
        logger.warning(f"[Network] Sous-réseau rejeté : {e}")
        return []
