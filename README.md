# DBX — Cloud-Native Database Backup & Recovery Platform

<div align="center">

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D.svg)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)

A **self-hostable, cloud-agnostic database backup and recovery platform** with automated scheduling, multi-database support, and comprehensive monitoring capabilities.

[Quick Start](#quick-start) • [CLI Reference](#cli-reference) • [Architecture](#architecture) • [Configuration](#configuration)

</div>

---

## 📋 Overview

DBX provides enterprise-grade database backup and recovery capabilities with a modern, user-friendly interface. Built with cloud-native principles, it enables organizations to:

- **Automate** database backups with flexible cron scheduling
- **Support** PostgreSQL and MongoDB out-of-the-box
- **Encrypt** credentials and backups for security
- **Recover** databases with point-in-time restore capabilities
- **Monitor** backup operations in real-time
- **Scale** with async job processing and automatic retries

### Key Features

✅ **Multi-Database Support** — PostgreSQL and MongoDB  
✅ **Flexible Storage** — Local filesystem or AWS S3  
✅ **Cron Scheduling** — Automated backup schedules  
✅ **Credential Encryption** — Fernet-based password encryption  
✅ **Async Processing** — Redis-backed job queue  
✅ **Automatic Retries** — Configurable retry logic with exponential backoff  
✅ **Comprehensive Logging** — Full audit trail for all operations  
✅ **CLI & REST API** — Multiple interfaces for integration  
✅ **Metadata Persistence** — PostgreSQL-backed job history  
✅ **Docker Native** — Docker Compose for instant deployment

---

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** (with Docker Compose v2)
- **Python 3.11+** (for local CLI development)
- **Git**

### Installation

1. **Clone the repository:**

   ```bash
   git clone <repository-url>
   cd dbx-platform
   ```

2. **Configure environment:**

   ```bash
   cp .env.example .env
   # Edit .env with your configuration (defaults work for local development)
   ```

3. **Start all services:**

   ```bash
   docker compose up --build -d
   ```

4. **Verify services:**

   ```bash
   docker compose ps
   ```

   All services should show "healthy" status.

5. **Install CLI (from project root):**

   ```bash
   pip install -e ./cli
   ```

6. **Verify installation:**
   ```bash
   dbx --help
   ```

#### Accessing Services

When running with Docker Compose:

- **From CLI running on host machine** → use `localhost:5433` for PostgreSQL, `localhost:6379` for Redis, API at `http://localhost:8000`
- **From inside a Docker container** → use service names: `postgres_meta:5432`, `redis:6379`

### Your First Backup

```bash
# Register your database (using docker service name for internal Docker network)
dbx db register \
  --name my-database \
  --type postgresql \
  --host postgres_meta \
  --port 5432 \
  --database mydb \
  --username dbx_user \
  --password dbx_pass

# List registered databases
dbx db list

# Trigger an on-demand backup
dbx backup run --db my-database

# Monitor the backup in real-time
dbx job status <job-id> --watch

# View backup logs
dbx job logs <job-id>
```

---

## 📚 CLI Reference

### Database Management

Register, list, and manage database connections:

```bash
# Register a new database
dbx db register \
  --name prod-db \
  --type postgresql \
  --host db.example.com \
  --port 5432 \
  --database mydb \
  --username admin

# List all registered databases
dbx db list

# Remove a database registration
dbx db remove <database-id>
```

### Backup Operations

Create and manage backups:

```bash
# Trigger an on-demand backup
dbx backup run --db prod-db

# List backup jobs with optional filters
dbx backup list --db prod-db --status SUCCEEDED --limit 20

# Configure automated backup schedule (cron format)
dbx backup schedule --db prod-db --cron "0 2 * * *"  # 2 AM daily

# View scheduled backup for a database
dbx backup list --db prod-db  # Shows scheduled backups
```

### Restore Operations

Restore databases from backups:

```bash
# Restore from a backup to a target database
dbx restore run \
  --backup <backup-job-id> \
  --target staging-db

# List all restore jobs
dbx job status --watch  # Monitor active jobs
```

### Job Monitoring

Monitor backup and restore operations:

```bash
# Check job status
dbx job status <job-id>

# Monitor job in real-time (updates every 3 seconds)
dbx job status <job-id> --watch

# View detailed logs for a job
dbx job logs <job-id>

# List recent jobs
dbx backup list --limit 10
```

---

## 🏗️ Architecture

DBX employs a **4-layer microservices architecture** for scalability and reliability:

```
┌─────────────────────────────────────────────────────────┐
│                   API Layer (FastAPI)                   │
│  REST endpoints for job mgmt, DB registration, status   │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                  Queue Layer (Redis)                    │
│        Async job distribution & state management        │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│               Worker Layer (Background Service)         │
│  pg_dump / mongodump execution with retry logic         │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│           Storage Layer (S3 / Local Filesystem)         │
│     Backup artifact persistence & retrieval             │
└─────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│         Metadata Database (PostgreSQL)                   │
│  Job records, logs, schedules, database credentials      │
└──────────────────────────────────────────────────────────┘
```

### Core Components

| Component       | Technology             | Purpose                      |
| --------------- | ---------------------- | ---------------------------- |
| **API Service** | FastAPI 0.111          | REST API & job orchestration |
| **Worker**      | Python multiprocessing | Backup/restore execution     |
| **Scheduler**   | APScheduler / croniter | Cron-based scheduling        |
| **Job Queue**   | Redis 7                | Async task distribution      |
| **Metadata DB** | PostgreSQL 15          | Configuration & audit trail  |
| **Storage**     | S3 / Local FS          | Backup artifact storage      |
| **CLI**         | Typer                  | Command-line interface       |

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file from `.env.example` and configure:

#### Database Configuration

```env
METADATA_DB_URL=postgresql://user:password@host:5432/dbx_metadata
POSTGRES_USER=dbx_user
POSTGRES_PASSWORD=dbx_pass
POSTGRES_DB=dbx_metadata
```

#### Redis Configuration

```env
REDIS_URL=redis://redis:6379/0
```

#### Storage Configuration

```env
# Choose storage backend
STORAGE_BACKEND=local              # or "s3"
LOCAL_STORAGE_PATH=./backups       # For local storage

# AWS S3 (required only if STORAGE_BACKEND=s3)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=dbx-backups
```

#### API Configuration

```env
API_HOST=0.0.0.0
API_PORT=8000
```

#### Worker Configuration

```env
WORKER_CONCURRENCY=2               # Parallel backup workers
MAX_RETRY_ATTEMPTS=3               # Max job retries
RETRY_DELAY_SECONDS=30             # Delay between retries
```

#### Security

```env
FERNET_KEY=your-fernet-key-here    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Docker Compose Configuration

DBX includes a complete `docker-compose.yml` that orchestrates:

- **dbx-postgres** — PostgreSQL metadata database (port 5433:5432)
- **dbx-redis** — Redis queue service (port 6379:6379)
- **dbx-api** — FastAPI application service (port 8000:8000)
- **dbx-worker** — Background worker service for job execution
- **dbx-scheduler** — Cron-based job scheduler service

**Note:** When registering databases in Docker, use the service name (`postgres_meta`) instead of `localhost`. For external access, use `localhost:5433`.

```bash
# View running containers
docker compose ps

# View logs for a service
docker compose logs -f dbx-api
docker compose logs -f dbx-worker
docker compose logs -f dbx-postgres

# Stop all services
docker compose down

# Remove volumes (WARNING: deletes database)
docker compose down -v
```

---

## 🔌 API Documentation

The API provides RESTful endpoints for programmatic access:

### Base URL

```
http://localhost:8000
```

### Health Check

```bash
GET /
# Response: { "status": "ok", "service": "dbx-api" }
```

### Interactive API Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Primary Endpoints

#### Databases

```
POST   /databases              Create database registration
GET    /databases              List registered databases
GET    /databases/{id}         Get database details
DELETE /databases/{id}         Remove database registration
```

#### Backups

```
POST   /backups                Create backup job
GET    /backups                List backup jobs
GET    /backups/{id}           Get backup job details
GET    /backups/{id}/logs      Get backup logs
POST   /backups/schedule       Create backup schedule
GET    /backups/schedule/{id}  Get schedule details
```

#### Restores

```
POST   /restores               Create restore job
GET    /restores               List restore jobs
GET    /restores/{id}          Get restore job details
```

#### Jobs

```
GET    /jobs/{id}/status       Get job status
```

---

## 🛠️ Development

### Setup Development Environment

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install all dependencies
pip install -r api/requirements.txt
pip install -r worker/requirements.txt
pip install -e cli/
pip install pytest pytest-asyncio httpx  # Testing dependencies
```

### Run Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/unit/test_compression.py -v

# Run with coverage
pytest tests/ --cov=worker --cov=api
```

### Start Development Services

```bash
# Start all services with logs
docker compose up --build

# Rebuild a specific service
docker compose build api
docker compose up api

# Run in background
docker compose up -d --build
```

### Database Migrations

DBX uses Alembic for database schema management:

```bash
# Generate migration from model changes
alembic -c api/migrations/alembic.ini revision --autogenerate -m "description"

# Apply migrations
alembic -c api/migrations/alembic.ini upgrade head

# Rollback one migration
alembic -c api/migrations/alembic.ini downgrade -1
```

---

## 📁 Project Structure

```
dbx-platform/ (root directory)
├── api/                       # FastAPI orchestration service
│   ├── __init__.py
│   ├── main.py               # FastAPI app entrypoint
│   ├── config.py             # Pydantic settings
│   ├── database.py           # SQLAlchemy engine & session
│   ├── requirements.txt       # API dependencies
│   ├── Dockerfile
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── database_model.py # RegisteredDatabase model
│   │   └── job_model.py      # BackupJob, RestoreJob models
│   ├── schemas/              # Pydantic request/response schemas
│   │   ├── __init__.py
│   │   ├── database_schema.py
│   │   └── job_schema.py
│   ├── routers/              # FastAPI route handlers
│   │   ├── __init__.py
│   │   ├── databases.py      # /databases endpoints
│   │   ├── backups.py        # /backups endpoints
│   │   ├── restores.py       # /restores endpoints
│   │   └── jobs.py           # /jobs endpoints
│   ├── services/             # Business logic layer
│   │   ├── __init__.py
│   │   └── database_service.py
│   ├── job_queue/            # Redis queue producer
│   │   ├── __init__.py
│   │   └── producer.py
│   └── migrations/           # Alembic database migrations
│       ├── alembic.ini
│       ├── env.py
│       └── versions/
│
├── worker/                    # Background job execution service
│   ├── __init__.py
│   ├── main.py               # Worker entrypoint & queue consumer
│   ├── config.py             # Configuration
│   ├── requirements.txt       # Worker dependencies
│   ├── Dockerfile
│   ├── executors/            # Database-specific backup/restore
│   │   ├── __init__.py
│   │   ├── base.py          # Abstract executor
│   │   ├── postgres_executor.py  # pg_dump / pg_restore
│   │   └── mongo_executor.py     # mongodump / mongorestore
│   ├── storage/              # Storage backend abstraction
│   │   ├── __init__.py
│   │   ├── base.py          # Abstract storage interface
│   │   ├── local_storage.py # Local filesystem implementation
│   │   └── s3_storage.py    # AWS S3 implementation
│   └── utils/                # Utility functions
│       ├── __init__.py
│       ├── compression.py   # gzip compress/decompress
│       └── checksum.py      # SHA-256 file checksum
│
├── cli/                       # Typer command-line interface
│   ├── __init__.py
│   ├── main.py               # CLI entrypoint (dbx command)
│   ├── config.py             # API base URL configuration
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── commands/             # Command modules
│       ├── __init__.py
│       ├── db.py            # dbx db register | list | remove
│       ├── backup.py        # dbx backup run | list | schedule
│       ├── restore.py       # dbx restore run
│       └── job.py           # dbx job status | logs
│
├── tests/                     # Test suite
│   ├── __init__.py
│   ├── conftest.py           # Pytest fixtures
│   ├── unit/                 # Unit tests
│   │   ├── __init__.py
│   │   ├── test_compression.py
│   │   ├── test_checksum.py
│   │   └── test_storage.py
│   └── integration/          # Integration tests
│       ├── __init__.py
│       ├── test_backup_workflow.py
│       └── test_restore_workflow.py
│
├── backups/                  # Local backup storage (when using local backend)
├── docker-compose.yml        # Docker service orchestration
├── .env.example              # Environment variable template
├── init_db.py               # Database initialization script
├── pyproject.toml           # Python project configuration
├── DEPLOYMENT_CHECKLIST.md  # Deployment verification guide
├── IMPLEMENTATION_COMPLETE.md # Implementation status
└── README.md                # This file
```

---

## 🔒 Security Considerations

### Password Encryption

- All database credentials are encrypted using Fernet (symmetric encryption) before storage
- FERNET_KEY must be generated and stored securely
- Never commit `.env` or unencrypted credentials to version control

### Data Protection

- Backup files can be compressed and stored with checksums
- Support for S3 server-side encryption (AES-256)
- Verify backup integrity using SHA-256 checksums

### Best Practices

1. Generate a strong FERNET_KEY and store it securely
2. Use strong passwords for PostgreSQL and Redis
3. Restrict database access to trusted networks
4. Regularly review backup logs and job status
5. Test restore procedures periodically
6. Back up your `.env` file and encryption keys

---

## 📊 Monitoring & Troubleshooting

### Common Issues

#### Services won't start

```bash
# Check logs
docker compose logs postgres_meta
docker compose logs redis
docker compose logs api

# Verify ports are available
lsof -i :8000   # API
lsof -i :5432   # PostgreSQL
lsof -i :6379   # Redis
```

#### Backup jobs failing

```bash
# Check worker logs
docker compose logs worker

# View job-specific logs
dbx job logs <job-id>

# Verify database connectivity
docker compose exec postgres_meta psql -U dbx_user -d dbx_metadata
```

#### CLI connection issues

```bash
# Check API health
curl http://localhost:8000/

# Verify environment variable
echo $DBX_API_URL  # Should be http://localhost:8000
```

### Health Checks

```bash
# API health
curl http://localhost:8000/

# Database connectivity
docker compose exec postgres_meta pg_isready

# Redis connectivity
docker compose exec redis redis-cli ping

# View all job statuses
dbx backup list
```

---

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes and add tests
4. Run `pytest tests/` to verify
5. Commit with clear messages (`git commit -m 'Add amazing feature'`)
6. Push to your branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

Please ensure:

- Code follows PEP 8 style guidelines
- All tests pass
- New features include tests
- Documentation is updated

---

## 📜 License

This project is licensed under the MIT License — see the LICENSE file for details.

---

## 📞 Support

For issues, questions, or suggestions:

- Open an issue on GitHub
- Check existing documentation in `/docs`
- Review logs with `docker compose logs <service>`

---

## 🗺️ Roadmap

- [ ] Support for MySQL/MariaDB
- [ ] Incremental backup support
- [ ] Web-based dashboard
- [ ] Backup deduplication
- [ ] Multi-region S3 replication
- [ ] Slack/email notifications
- [ ] RBAC and authentication
- [ ] Backup encryption at rest

---

<div align="center">

Made with ❤️ for reliable database backups

**[Report a Bug](https://github.com/issues) · [Request a Feature](https://github.com/issues)**

</div>
