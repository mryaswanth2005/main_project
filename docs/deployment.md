# Deployment Guide

## Prerequisites
- Docker & Docker Compose v2+
- 4 GB+ RAM (PyTorch models)
- Ports 3000, 8000, 5432, 27017 available

---

## Quick Start (Docker)

```bash
# 1. Configure environment
cp .env.example .env
nano .env   # Set your SECRET_KEY, DB passwords

# 2. Build & start all services
docker-compose up -d --build

# 3. Verify health
curl http://localhost:8000/health
# → {"status": "healthy", "version": "1.0.0"}

# 4. Access frontend
open http://localhost:3000
```

---

## Environment Variables

| Variable           | Default                  | Description                    |
|-------------------|--------------------------|--------------------------------|
| SECRET_KEY        | (required)               | JWT signing secret             |
| POSTGRES_USER     | rzero                    | PostgreSQL username            |
| POSTGRES_PASSWORD | rzero_secret             | PostgreSQL password            |
| POSTGRES_DB       | rzero_learning           | Database name                  |
| MONGO_USER        | rzero                    | MongoDB username               |
| MONGO_PASSWORD    | rzero_secret             | MongoDB password               |
| RZERO_HIDDEN_DIM  | 512                      | Reasoning network hidden dim   |
| RZERO_NUM_LAYERS  | 4                        | Transformer layers             |
| RZERO_LR          | 0.001                    | Learning rate                  |

---

## Production Considerations

### Security
- Change all default passwords in `.env`
- Set a strong `SECRET_KEY` (min 32 chars random)
- Enable HTTPS via reverse proxy (nginx/caddy)
- Restrict CORS origins in `main.py`

### Scaling
- Backend: Increase `--workers` in Dockerfile CMD (CPU-bound tasks)
- PostgreSQL: Add connection pooling (PgBouncer)
- MongoDB: Replica set for read scaling
- Frontend: CDN for static assets

### Monitoring
- `/health` endpoint for liveness probes
- `/api/analytics/system-status` for R-Zero agent health
- Add Prometheus metrics exporter for production

### Backups
```bash
# PostgreSQL backup
docker exec rzero-postgres pg_dump -U rzero rzero_learning > backup.sql

# MongoDB backup
docker exec rzero-mongodb mongodump --out /data/backup
docker cp rzero-mongodb:/data/backup ./mongo-backup
```

---

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start PostgreSQL and MongoDB locally, then:
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

---

## Troubleshooting

| Issue                          | Solution                                          |
|-------------------------------|---------------------------------------------------|
| Backend can't reach Postgres  | Check `DATABASE_URL` and postgres health          |
| MongoDB auth failure          | Verify `MONGO_USER`/`MONGO_PASSWORD` match        |
| PyTorch out of memory         | Reduce `RZERO_HIDDEN_DIM` or `RZERO_NUM_LAYERS`  |
| Frontend API 404              | Check `NEXT_PUBLIC_API_URL` points to backend     |
| Token expired                 | Re-login; adjust `ACCESS_TOKEN_EXPIRE` if needed  |
