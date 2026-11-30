# NetSentinel — Supervision Réseau Locale & Analyse de Logs (SOC)

**NetSentinel** est une plateforme locale de supervision réseau (*LAN Monitoring*), de détection d'intrusions légères et d'analyse de logs système/pare-feu, dotée d'une interface web sombre de type **SOC (Security Operations Center)**.

Compatible **Windows** et **Linux**.

---

## Architecture & Stack Technique

```
Projet-Réseau-Surveillance/
├── backend/              # API REST Python (FastAPI + SQLAlchemy + SQLite)
│   ├── app/
│   │   ├── main.py       # Point d'entrée FastAPI, CORS, gestion des erreurs
│   │   ├── database.py   # Connexion SQLite (mode WAL) & sessions
│   │   ├── models.py     # Modèles ORM (devices, scan_history, alerts, log_reports)
│   │   ├── schemas.py    # Schémas de validation Pydantic v2
│   │   ├── routers/      # Endpoints REST (devices, scans, alerts, logs, stats)
│   │   ├── services/     # Moteur de scan, parseur de logs, moteur d'alertes
│   │   └── utils/        # Détection réseau/CIDR & lookup OUI (constructeur MAC)
│   ├── seed_demo.py      # Script de peuplement avec données réalistes
│   └── requirements.txt
├── frontend/             # Interface React 18 + Vite + Tailwind CSS
│   └── src/
│       ├── pages/        # Vue d'ensemble, Inventaire, Alertes, Analyseur de Logs
│       ├── components/   # Graphiques Recharts, tableaux, modales, console logs
│       ├── hooks/        # Hooks API & polling d'état de scan
│       └── api/          # Client HTTP (/api -> localhost:8000 via proxy Vite)
└── sample_auth.log       # Fichier log SSH simulé généré par seed_demo.py
```

- **Backend :** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0, SQLite, Pydantic v2, Scapy, `netifaces`, `mac-vendor-lookup`.
- **Frontend :** React 18, TypeScript, Vite, Tailwind CSS, Lucide-React, Recharts.

---

## Prérequis & Droits Système pour le Scan Réseau

Le moteur de découverte (`backend/app/services/scanner.py`) utilise deux stratégies :
1. **ARP Sweep via Scapy** *(recommandé)* : découvre tous les hôtes actifs du sous-réseau local **avec leur adresse MAC** et permet d'identifier le constructeur (OUI).
2. **Ping Sweep** *(fallback automatique)* : si Scapy ne dispose pas des droits raw-socket ou du pilote réseau, le scanner bascule automatiquement sur un ping sweep concurrent en Python pur (les adresses MAC ne sont alors pas récupérables, et une MAC synthétique déterministe est attribuée).

### Sous Windows

1. **Python 3.11+** et **Node.js 18+**.
2. **Npcap** *(requis pour le scan ARP avec Scapy)* :
   - Téléchargez et installez [Npcap](https://npcap.com/#download).
   - Lors de l'installation, cochez impérativement **"Install Npcap in WinPcap API-compatible Mode"**.
3. **Privilèges :** Lancez le terminal (PowerShell ou Invite de commandes) **en tant qu'Administrateur** pour exécuter le backend si Scapy requiert un accès direct aux interfaces réseau.
4. *Note PowerShell :* si l'exécution de scripts PowerShell est restreinte (`npm.ps1` bloqué), utilisez `npm.cmd` à la place de `npm`.

### Sous Linux (Ubuntu / Debian / Kali / Fedora)

1. **Python 3.11+** (avec `python3-venv`), **Node.js 18+**, et `libpcap` :
   ```bash
   sudo apt update
   sudo apt install -y python3-venv python3-pip libpcap-dev iputils-ping
   ```
2. **Privilèges pour les raw sockets (Scapy ARP) :**
   - **Option A — Lancement avec `sudo`** *(simple pour les tests locaux)* :
     ```bash
     sudo .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
     ```
   - **Option B — Capabilities Linux** *(recommandé pour éviter d'exécuter tout le serveur en `root`)* :
     ```bash
     sudo setcap cap_net_raw,cap_net_admin=eip $(readlink -f .venv/bin/python)
     ```
     Vous pourrez ensuite lancer `uvicorn` avec votre utilisateur normal.

---

## Installation

### 1. Backend (`/backend`)

```bash
cd backend

# Créer et activer l'environnement virtuel
# Linux / macOS :
python3 -m venv .venv
source .venv/bin/activate

# Windows (PowerShell) :
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Installer les dépendances Python
pip install -r requirements.txt

# (Optionnel) Copier la configuration par défaut
cp .env.example .env
```

Variables configurables dans `backend/.env` (voir `backend/.env.example`) :

| Variable | Valeur par défaut | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Adresse d'écoute Uvicorn |
| `PORT` | `8000` | Port de l'API FastAPI |
| `DEBUG` | `false` | Active `/api/docs`, `/api/redoc` et les détails d'erreur 500 si `true` |
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Origines CORS autorisées |
| `API_SECRET_KEY` | *(vide)* | Clé exigée dans `X-API-Key` sur les routes `POST`/`PATCH` si définie |
| `REQUIRE_API_KEY` | `false` | Force le rejet (503) si `API_SECRET_KEY` est vide |
| `DATABASE_URL` | `sqlite:///./netsentinel.db` | Chemin de la base SQLite |
| `SCAN_TIMEOUT` | `2` | Timeout ARP / Ping (secondes) |
| `PORT_SCAN_TIMEOUT` | `0.5` | Timeout connexion TCP par port |
| `SCAN_COOLDOWN_SECONDS` | `30` | Délai anti-spam (`429`) entre deux scans |
| `UPLOAD_DIR` | `./uploads` | Répertoire des logs importés |
| `MAX_UPLOAD_SIZE_MB` | `5` | Taille maximale d'upload de log (Mo) |
| `BRUTEFORCE_THRESHOLD` | `5` | Alerte brute-force au-delà de N échecs |

> Si vous configurez `API_SECRET_KEY` dans `backend/.env`, copiez `frontend/.env.example` vers `frontend/.env` et renseignez la même clé dans `VITE_API_KEY`.

### 2. Peupler la base de démonstration (optionnel mais recommandé)

Le script `seed_demo.py` initialise les tables SQLite avec 11 équipements, 5 scans historiques, 8 alertes, 1 rapport de log et génère `sample_auth.log` à la racine du projet :

```bash
cd backend
python seed_demo.py
```

### 3. Frontend (`/frontend`)

```bash
cd frontend
npm install
# ou sous Windows PowerShell si npm.ps1 est bloqué :
npm.cmd install
```

---

## Lancement

Ouvrez **deux terminaux** :

### Terminal 1 — Lancer le Backend (port `8000`)

```bash
cd backend
# Avec l'environnement virtuel activé (avec sudo sous Linux si sans setcap) :
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API disponible sur : `http://localhost:8000`
- Documentation interactive Swagger : `http://localhost:8000/api/docs`
- Documentation ReDoc : `http://localhost:8000/api/redoc`

### Terminal 2 — Lancer le Frontend (port `5173`)

```bash
cd frontend
npm run dev
# ou sous Windows PowerShell :
npm.cmd run dev
```

Accédez à l'interface web sur : **`http://localhost:5173`**

> Le serveur de développement Vite redirige automatiquement toutes les requêtes `/api/*` vers `http://localhost:8000` (`vite.config.ts`).

---

## Fonctionnalités & API

### Supervision Réseau (`scanner.py`)
- Détection automatique de l'interface active et du sous-réseau local (ex. `192.168.1.0/24`).
- Découverte des hôtes actifs (ARP / Ping), résolution DNS inverse, identification constructeur via adresse MAC (OUI).
- Scan TCP concurrent des ports critiques : `21, 22, 23, 25, 53, 80, 110, 139, 443, 445, 1900, 3306, 3389, 5432, 8000, 8080, 8443`.
- **Moteur de comparaison (Diff) :**
  - Nouvelle adresse MAC inconnue → Alerte `WARNING` (`NEW_DEVICE`).
  - Équipement approuvé (`is_trusted=True`) passé hors ligne → Alerte `INFO` (`DEVICE_OFFLINE`).
  - Ouverture d'un port sensible (`21, 22, 23, 445, 3389`) → Alerte `CRITICAL` (`PORT_CHANGE`).

### Analyseur de Logs (`log_analyzer.py`)
- Supporte les fichiers `.log` et `.txt` (`auth.log` Linux, SSH, PAM, pare-feu UFW/iptables, logs système).
- Extraction des échecs d'authentification, blocages pare-feu et erreurs critiques (`CRITICAL`, `ERROR`, `segfault`, `kernel panic`, `oom-killer`).
- Génération automatique d'une alerte `CRITICAL` (`LOG_BRUTEFORCE`) lorsqu'une même IP dépasse 5 échecs d'authentification dans un fichier.
- Bouton **"Charger un fichier de log d'exemple"** intégré dans l'interface pour tester immédiatement avec un log d'attaque SSH simulée (`sample_auth.log`).

### Principaux Endpoints REST

| Méthode | Endpoint | Rôle |
|---|---|---|
| `GET` | `/api/health` | Vérification de l'état de l'API |
| `POST` | `/api/scan/run` | Lance un scan réseau en arrière-plan (`BackgroundTasks`) |
| `GET` | `/api/scan/status` | Indique si un scan est en cours |
| `GET` | `/api/scan/history` | Historique des scans exécutés |
| `GET` | `/api/devices` | Liste des équipements (filtres `online`, `trusted`, `dtype`, `search`) |
| `PATCH` | `/api/devices/{id}` | Modifie `custom_alias`, `device_type` et `is_trusted` |
| `GET` | `/api/alerts` | Liste des alertes (filtres `severity`, `category`, `resolved`) |
| `PATCH` | `/api/alerts/{id}/resolve` | Acquitte une alerte |
| `POST` | `/api/logs/upload` | Importe et analyse un fichier `.log` ou `.txt` |
| `GET` | `/api/logs/reports` | Historique des rapports d'analyse de logs |
| `GET` | `/api/logs/sample` | Retourne un faux fichier `auth.log` d'exemple |
| `GET` | `/api/stats/dashboard` | Agrégats KPI, top IPs agressives, types d'équipements, alertes critiques |

---

## Utilisation Rapide & Test

1. Lancez le backend et le frontend comme indiqué ci-dessus.
2. Si vous avez exécuté `seed_demo.py`, le tableau de bord affiche immédiatement des équipements, alertes et graphiques de démonstration.
3. Cliquez sur **"Lancer un Scan Réseau"** dans la barre latérale pour scanner votre propre réseau local.
4. Rendez-vous dans **Inventaire Réseau** pour renommer vos machines connues et cliquer sur le bouclier afin de les marquer comme appareils de confiance.
5. Rendez-vous dans **Analyseur de Logs**, glissez-déposez [sample_auth.log](./sample_auth.log) ou cliquez sur **"Charger un fichier de log d'exemple"** pour observer la détection de brute-force SSH en action.
