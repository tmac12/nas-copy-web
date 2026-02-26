# NAS Copy Web

Web app self-hosted per sfogliare file su un server Linux e copiarli su un NAS montato via Samba/CIFS, senza accesso SSH da parte dell'utente finale.

## Features

- File explorer web su sorgenti consentite (whitelist)
- Selezione multipla di file/cartelle
- Creazione job asincroni di copia (`rsync`)
- Progress, stato job e log tail
- Sicurezza base su path traversal e input

## Architettura

- `api` (FastAPI): UI + REST API
- `worker` (RQ): esecuzione job copia
- `redis`: queue backend
- `db` (PostgreSQL): stato job + log

## Requisiti

- Docker + Docker Compose
- NAS gia montato sull'host (esempio: `/mnt/nas` su Linux, `/Volumes/...` su macOS)
- Cartelle sorgenti presenti sull'host (esempio: `Downloads`)

## Quick Start

1. Clona il repository.
2. Crea il file env:

```bash
cp .env.example .env
```

3. Modifica `.env` con i tuoi path host:

- `HOST_VIDEOS_PATH`
- `HOST_IMPORT_PATH` (opzionale, puo essere una cartella vuota)
- `HOST_NAS_PATH`

4. Avvia:

```bash
docker compose pull
docker compose up -d
```

5. Apri [http://localhost:8080](http://localhost:8080)

## Configurazione principale

`docker-compose.yml` usa variabili da `.env`.

- `HOST_VIDEOS_PATH`: path host montato in container come `/srv/videos` (read-only)
- `HOST_IMPORT_PATH`: path host montato come `/srv/import` (read-only)
- `HOST_NAS_PATH`: path host montato come `/mnt/nas` (read-write)
- `NAS_ROOT`: destinazione logica dentro container (default: `/mnt/nas/multimedia`)

Destinazione finale per un job:

`{NAS_ROOT}/{year}/{project_name}`

## API principali

- `GET /sources`
- `GET /files?source_id=videos&path=/2026&ext=.mp4,.mkv`
- `POST /jobs/copy`
- `GET /jobs/{job_id}`

## Sicurezza (MVP)

- Le sorgenti sono whitelistate (`SOURCE_ROOTS_JSON`)
- Validazione `realpath` per impedire escape dalla root
- `project_name` limitato a `[A-Za-z0-9._-]`
- `year` valido solo in formato `YYYY`

## Sviluppo locale (senza Docker)

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
```

Per buildare l'immagine localmente da sorgente invece di usare quella da GHCR:

```bash
docker compose up --build
```

## GitHub readiness inclusa

- `LICENSE` (MIT)
- `.dockerignore`
- `.env.example`
- GitHub Actions CI: compile check Python + `docker compose config`
- GitHub Actions release: build/push Docker image su GHCR quando pubblichi un tag `v*` su commit contenuto in `main`

## Release v0.1.0

- Versione applicativa: `0.1.0` (`/api/app/main.py`)
- Note di rilascio: `CHANGELOG.md`

Per creare la release:

```bash
git add .
git commit -m "Release v0.1.0"
git tag -a v0.1.0 -m "v0.1.0"
git push origin main
git push origin v0.1.0
```

Quando il tag arriva su GitHub:

- viene verificato che il commit taggato appartenga a `main`
- viene costruita e pubblicata l'immagine Docker in `ghcr.io/tmac12/nas-copy-web:v0.1.0`
- viene aggiornato anche il tag `ghcr.io/tmac12/nas-copy-web:latest`
- viene creata la GitHub Release

## Struttura repository

```text
.
├── api/
│   ├── app/
│   ├── Dockerfile
│   └── requirements.txt
├── .github/workflows/ci.yml
├── docker-compose.yml
├── .env.example
└── README.md
```
