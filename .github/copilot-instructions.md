# 🗄️ Cloud-Native Database Backup & Recovery Platform
## 📐 PROJECT OVERVIEW

Build a **self-hostable, cloud-agnostic database backup and recovery platform** with:

- A **FastAPI** backend that orchestrates backup jobs
- A **Redis** queue for asynchronous task execution
- **Worker services** that run `pg_dump` / `mongodump`
- **AWS S3 or local file system** for backup storage
- A **PostgreSQL** database for metadata (job records, logs, history)
- A **Typer CLI** (`dbx`) that talks to the API
- Everything containerized with **Docker Compose**

---

## 🗂️ FINAL PROJECT STRUCTURE

```
dbx-platform/
│
├── docker-compose.yml              # Orchestrates all services
├── .env.example                    # Environment variable template
├── README.md
│
├── api/                            # FastAPI orchestration service
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                     # App entrypoint, router registration
│   ├── config.py                   # Settings via pydantic-settings
│   ├── database.py                 # SQLAlchemy engine + session
│   │
│   ├── models/                     # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── database_model.py       # RegisteredDatabase model
│   │   └── job_model.py            # BackupJob, RestoreJob models
│   │
│   ├── schemas/                    # Pydantic request/response schemas
│   │   ├── __init__.py
│   │   ├── database_schema.py
│   │   └── job_schema.py
│   │
│   ├── routers/                    # FastAPI route handlers
│   │   ├── __init__.py
│   │   ├── databases.py            # /databases endpoints
│   │   ├── backups.py              # /backups endpoints
│   │   ├── restores.py             # /restores endpoints
│   │   └── jobs.py                 # /jobs endpoints
│   │
│   ├── services/                   # Business logic layer
│   │   ├── __init__.py
│   │   ├── database_service.py     # DB registration logic
│   │   ├── job_service.py          # Job creation + status updates
│   │   └── scheduler_service.py   # Cron schedule management
│   │
│   └── queue/
│       ├── __init__.py
│       └── producer.py             # Redis queue publisher
│
├── worker/                         # Worker execution engine
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                     # Worker entrypoint, queue consumer loop
│   ├── config.py
│   │
│   ├── executors/                  # Database-specific backup/restore logic
│   │   ├── __init__.py
│   │   ├── base.py                 # Abstract base executor
│   │   ├── postgres_executor.py    # pg_dump / pg_restore
│   │   └── mongo_executor.py       # mongodump / mongorestore
│   │
│   ├── storage/                    # Storage backend abstraction
│   │   ├── __init__.py
│   │   ├── base.py                 # Abstract storage interface
│   │   ├── s3_storage.py           # AWS S3 implementation
│   │   └── local_storage.py        # Local filesystem implementation
│   │
│   └── utils/
│       ├── __init__.py
│       ├── compression.py          # gzip compress / decompress
│       └── checksum.py             # SHA-256 file checksum
│
├── cli/                            # Typer CLI application
│   ├── requirements.txt
│   ├── main.py                     # CLI entrypoint (dbx)
│   ├── config.py                   # API base URL config
│   │
│   └── commands/
│       ├── __init__.py
│       ├── db.py                   # dbx db register | list | remove
│       ├── backup.py               # dbx backup run | list | schedule
│       ├── restore.py              # dbx restore run
│       └── job.py                  # dbx job status | logs
│
└── tests/
    ├── conftest.py                 # Pytest fixtures
    ├── unit/
    │   ├── test_compression.py
    │   ├── test_checksum.py
    │   ├── test_job_model.py
    │   └── test_storage.py
    └── integration/
        ├── test_backup_workflow.py
        └── test_restore_workflow.py
```

---

## ⚙️ PHASE 0 — ENVIRONMENT SETUP

### 0.1 Prerequisites

```
Ensure the following are installed:
  - Python 3.11+
  - Docker Desktop (with Docker Compose v2)
  - Git
  - VS Code with GitHub Copilot extension
```

### 0.2 Initialize the project

```bash
mkdir dbx-platform && cd dbx-platform
git init
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

### 0.3 Create `.env.example`

```
Copilot: Create a file called .env.example with the following variables.
Add a corresponding .env (gitignored) with real values for local development.

Variables needed:

  # PostgreSQL Metadata DB
  METADATA_DB_URL=postgresql://dbx_user:dbx_pass@localhost:5432/dbx_metadata

  # Redis
  REDIS_URL=redis://localhost:6379/0

  # Storage backend: "s3" or "local"
  STORAGE_BACKEND=local
  LOCAL_STORAGE_PATH=./backups

  # AWS S3 (only needed if STORAGE_BACKEND=s3)
  AWS_ACCESS_KEY_ID=your_access_key
  AWS_SECRET_ACCESS_KEY=your_secret_key
  AWS_REGION=us-east-1
  S3_BUCKET_NAME=dbx-backups

  # API
  API_HOST=0.0.0.0
  API_PORT=8000

  # Worker
  WORKER_CONCURRENCY=2
  MAX_RETRY_ATTEMPTS=3
  RETRY_DELAY_SECONDS=30
```

---

## 🐳 PHASE 1 — DOCKER COMPOSE

### Copilot instruction:

```
Create docker-compose.yml that defines the following services:

1. postgres_meta
   - Image: postgres:15-alpine
   - Environment: POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB (all from .env)
   - Volume: pgdata:/var/lib/postgresql/data
   - Port: 5432:5432
   - Healthcheck: pg_isready

2. redis
   - Image: redis:7-alpine
   - Port: 6379:6379
   - Healthcheck: redis-cli ping

3. api
   - Build context: ./api
   - Depends on: postgres_meta (healthy), redis (healthy)
   - Ports: 8000:8000
   - Environment: load from .env file
   - Volumes: .:/app (for development hot reload)
   - Command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

4. worker
   - Build context: ./worker
   - Depends on: postgres_meta (healthy), redis (healthy)
   - Environment: load from .env file
   - Volumes:
       - .:/app
       - ./backups:/backups    # local backup storage mount

5. worker_scheduler
   - Same image as worker
   - Command: python main.py --mode scheduler
   - Depends on: api (service_started)

Volumes: pgdata
Networks: default bridge network
```

---

## 🗃️ PHASE 2 — API SERVICE

### 2.1 `api/requirements.txt`

```
Copilot: Create api/requirements.txt with these dependencies:

  fastapi==0.111.0
  uvicorn[standard]==0.29.0
  sqlalchemy==2.0.30
  alembic==1.13.1
  psycopg2-binary==2.9.9
  pydantic==2.7.1
  pydantic-settings==2.2.1
  redis==5.0.4
  python-dotenv==1.0.1
  httpx==0.27.0            # for async HTTP in tests
  croniter==2.0.5          # for cron schedule validation
```

### 2.2 `api/config.py`

```
Copilot: Create api/config.py using pydantic-settings.

Define a Settings class that reads all variables from the .env file:
  - METADATA_DB_URL: str
  - REDIS_URL: str
  - STORAGE_BACKEND: str = "local"
  - LOCAL_STORAGE_PATH: str = "./backups"
  - S3_BUCKET_NAME: str = ""
  - AWS_REGION: str = "us-east-1"
  - MAX_RETRY_ATTEMPTS: int = 3

Create a cached get_settings() function using @lru_cache.
```

### 2.3 `api/database.py`

```
Copilot: Create api/database.py.

  - Create a SQLAlchemy engine using METADATA_DB_URL from settings
  - Create a SessionLocal factory (autocommit=False, autoflush=False)
  - Define a Base declarative base
  - Define a get_db() dependency that yields a session and closes it on exit
  - Add a create_all_tables() function that calls Base.metadata.create_all()
```

### 2.4 `api/models/database_model.py`

```
Copilot: Create the RegisteredDatabase SQLAlchemy model.

Table name: registered_databases

Columns:
  - id: UUID, primary key, default uuid4, server_default=text("gen_random_uuid()")
  - name: String(100), not null, unique       — human-readable alias (e.g. "prod-db")
  - db_type: String(20), not null             — "postgresql" or "mongodb"
  - host: String(255), not null
  - port: Integer, not null
  - database_name: String(100), not null      — the database name to back up
  - username: String(100), not null
  - password_encrypted: String(500), not null — store encrypted (use Fernet from cryptography)
  - created_at: DateTime, default=utcnow
  - updated_at: DateTime, default=utcnow, onupdate=utcnow
  - is_active: Boolean, default=True

Add a property connection_string that assembles the DSN from fields.
```

### 2.5 `api/models/job_model.py`

```
Copilot: Create two SQLAlchemy models: BackupJob and RestoreJob.

--- BackupJob ---
Table: backup_jobs
Columns:
  - id: UUID, primary key, default uuid4
  - database_id: UUID, ForeignKey("registered_databases.id"), not null
  - status: String(20), not null, default="PENDING"
    (allowed values: PENDING, RUNNING, SUCCEEDED, FAILED, RETRYING, CANCELLED)
  - trigger: String(20), default="manual"   — "manual" or "scheduled"
  - storage_backend: String(10)             — "s3" or "local"
  - storage_path: String(500)               — path/key where backup is stored
  - file_size_bytes: BigInteger             — size of the compressed archive
  - checksum: String(64)                    — SHA-256 hash of the file
  - retry_count: Integer, default=0
  - error_message: Text                     — last error message if FAILED
  - started_at: DateTime
  - completed_at: DateTime
  - created_at: DateTime, default=utcnow
  - logs: relationship to BackupJobLog

--- BackupJobLog ---
Table: backup_job_logs
Columns:
  - id: UUID, primary key
  - job_id: UUID, ForeignKey("backup_jobs.id")
  - level: String(10)                       — "INFO", "WARNING", "ERROR"
  - message: Text
  - created_at: DateTime, default=utcnow

--- RestoreJob ---
Table: restore_jobs
Columns:
  - id: UUID, primary key, default uuid4
  - backup_job_id: UUID, ForeignKey("backup_jobs.id"), not null
  - target_database_id: UUID, ForeignKey("registered_databases.id"), not null
  - status: String(20), default="PENDING"
  - verified: Boolean, default=False        — True if post-restore verification passed
  - error_message: Text
  - started_at: DateTime
  - completed_at: DateTime
  - created_at: DateTime, default=utcnow

--- BackupSchedule ---
Table: backup_schedules
Columns:
  - id: UUID, primary key
  - database_id: UUID, ForeignKey("registered_databases.id"), unique
  - cron_expression: String(100), not null  — e.g. "0 2 * * *"
  - is_active: Boolean, default=True
  - last_run_at: DateTime
  - next_run_at: DateTime
  - created_at: DateTime, default=utcnow
```

### 2.6 `api/schemas/`

```
Copilot: Create Pydantic v2 schemas for request validation and API responses.

--- database_schema.py ---

DatabaseCreate:
  - name: str (min_length=1, max_length=100)
  - db_type: Literal["postgresql", "mongodb"]
  - host: str
  - port: int (ge=1, le=65535)
  - database_name: str
  - username: str
  - password: str (write-only, excluded from responses)

DatabaseResponse:
  - id: UUID
  - name: str
  - db_type: str
  - host: str
  - port: int
  - database_name: str
  - username: str
  - is_active: bool
  - created_at: datetime

--- job_schema.py ---

BackupCreate:
  - database_id: UUID

BackupResponse:
  - id: UUID
  - database_id: UUID
  - status: str
  - trigger: str
  - storage_backend: Optional[str]
  - storage_path: Optional[str]
  - file_size_bytes: Optional[int]
  - checksum: Optional[str]
  - retry_count: int
  - error_message: Optional[str]
  - started_at: Optional[datetime]
  - completed_at: Optional[datetime]
  - created_at: datetime

BackupJobLogResponse:
  - id: UUID
  - level: str
  - message: str
  - created_at: datetime

RestoreCreate:
  - backup_job_id: UUID
  - target_database_id: UUID

RestoreResponse:
  - id: UUID
  - backup_job_id: UUID
  - target_database_id: UUID
  - status: str
  - verified: bool
  - error_message: Optional[str]
  - created_at: datetime

ScheduleCreate:
  - database_id: UUID
  - cron_expression: str  — validate using croniter

ScheduleResponse:
  - id: UUID
  - database_id: UUID
  - cron_expression: str
  - is_active: bool
  - next_run_at: Optional[datetime]
  - last_run_at: Optional[datetime]

All response schemas: model_config = ConfigDict(from_attributes=True)
```

### 2.7 `api/routers/databases.py`

```
Copilot: Create the /databases router with these endpoints:

POST   /databases          → Register a new database
                             Validate, encrypt password using Fernet,
                             save to DB, return DatabaseResponse (201)

GET    /databases          → List all active registered databases
                             Return List[DatabaseResponse]

GET    /databases/{db_id}  → Get a specific database by ID
                             Return DatabaseResponse or 404

DELETE /databases/{db_id}  → Soft-delete (set is_active=False)
                             Return 204

All routes use: db: Session = Depends(get_db)
Tag: "Databases"
Prefix: /databases
```

### 2.8 `api/routers/backups.py`

```
Copilot: Create the /backups router with these endpoints:

POST   /backups                         → Create and enqueue a backup job
                                          1. Validate database_id exists and is active
                                          2. Create BackupJob with status=PENDING in DB
                                          3. Publish job to Redis queue "backup_jobs"
                                             payload: { job_id, database_id, db_type,
                                                        host, port, database_name,
                                                        username, password_encrypted }
                                          4. Return BackupResponse (202 Accepted)

GET    /backups                         → List all backup jobs
                                          Query params: database_id (optional), status (optional)
                                          Return List[BackupResponse]

GET    /backups/{job_id}                → Get a specific backup job
                                          Return BackupResponse or 404

GET    /backups/{job_id}/logs           → Get logs for a backup job
                                          Return List[BackupJobLogResponse]

POST   /backups/schedule                → Set or update a cron schedule for a database
                                          Validate cron with croniter
                                          Calculate next_run_at from cron expression
                                          Return ScheduleResponse (201)

GET    /backups/schedule/{database_id}  → Get schedule for a database
                                          Return ScheduleResponse or 404

DELETE /backups/schedule/{database_id}  → Deactivate schedule (set is_active=False)
                                          Return 204

Tag: "Backups"
Prefix: /backups
```

### 2.9 `api/routers/restores.py`

```
Copilot: Create the /restores router:

POST  /restores         → Create and enqueue a restore job
                          1. Validate backup_job_id (must exist, status=SUCCEEDED)
                          2. Validate target_database_id (must exist, is_active)
                          3. Create RestoreJob with status=PENDING
                          4. Publish to Redis queue "restore_jobs"
                             payload: { restore_job_id, backup_job_id, storage_path,
                                        storage_backend, target_database_id,
                                        target_host, target_port, target_db_name,
                                        target_username, target_password_encrypted }
                          5. Return RestoreResponse (202)

GET   /restores         → List all restore jobs
GET   /restores/{id}    → Get specific restore job

Tag: "Restores"
Prefix: /restores
```

### 2.10 `api/routers/jobs.py`

```
Copilot: Create the /jobs router:

GET  /jobs/{job_id}/status  → Return just { job_id, status, updated_at }
                               Check both backup_jobs and restore_jobs tables

Tag: "Jobs"
Prefix: /jobs
```

### 2.11 `api/main.py`

```
Copilot: Create api/main.py — the FastAPI application entrypoint.

  - Create FastAPI app with:
      title="DBX — Database Backup Platform"
      version="1.0.0"
      description="Cloud-native database backup and recovery"

  - Include all routers: databases, backups, restores, jobs

  - Add a startup event (lifespan) that calls create_all_tables()
    so tables are created automatically on first run

  - Add a GET / health check endpoint returning
    { "status": "ok", "service": "dbx-api" }

  - Add CORS middleware (allow_origins=["*"] for development)
```

### 2.12 `api/queue/producer.py`

```
Copilot: Create api/queue/producer.py.

  - Initialize a Redis client using the REDIS_URL from settings
  - Define publish_backup_job(payload: dict) that:
      Serializes payload to JSON
      Pushes to Redis list "backup_jobs" using LPUSH
  - Define publish_restore_job(payload: dict) that:
      Pushes to Redis list "restore_jobs" using LPUSH
  - Handle connection errors gracefully and raise HTTPException 503
```

---

## ⚙️ PHASE 3 — WORKER SERVICE

### 3.1 `worker/requirements.txt`

```
Copilot: Create worker/requirements.txt:

  redis==5.0.4
  boto3==1.34.84
  psycopg2-binary==2.9.9
  sqlalchemy==2.0.30
  pydantic-settings==2.2.1
  python-dotenv==1.0.1
  cryptography==42.0.5
```

### 3.2 `worker/utils/compression.py`

```
Copilot: Create worker/utils/compression.py.

compress_file(source_path: str, dest_path: str) -> str:
  - Read source file in binary mode
  - Write gzip-compressed output to dest_path
  - Return dest_path
  - Log progress for large files

decompress_file(source_path: str, dest_path: str) -> str:
  - Read gzip file, decompress, write to dest_path
  - Return dest_path
```

### 3.3 `worker/utils/checksum.py`

```
Copilot: Create worker/utils/checksum.py.

compute_sha256(file_path: str) -> str:
  - Read file in 8192-byte chunks
  - Return lowercase hex SHA-256 digest

verify_checksum(file_path: str, expected: str) -> bool:
  - Compute checksum and compare to expected
  - Return True if match, raise ValueError if mismatch
```

### 3.4 `worker/storage/base.py`

```
Copilot: Create an abstract base class for storage backends.

class BaseStorage(ABC):

  @abstractmethod
  def upload(self, local_path: str, remote_key: str) -> str:
    """Upload file and return the remote key/path."""

  @abstractmethod
  def download(self, remote_key: str, local_path: str) -> str:
    """Download file and return local path."""

  @abstractmethod
  def exists(self, remote_key: str) -> bool:
    """Check if a file exists at remote_key."""

  @abstractmethod
  def get_url(self, remote_key: str) -> str:
    """Return a URL or path reference for the file."""
```

### 3.5 `worker/storage/local_storage.py`

```
Copilot: Implement LocalStorage(BaseStorage).

  - __init__: take base_path from config, create directory if not exists
  - upload: copy file to base_path/remote_key (create subdirs as needed)
  - download: copy from base_path/remote_key to local_path
  - exists: os.path.exists check
  - get_url: return absolute path string
```

### 3.6 `worker/storage/s3_storage.py`

```
Copilot: Implement S3Storage(BaseStorage) using boto3.

  - __init__: create boto3 S3 client with credentials from config
  - upload: s3_client.upload_file with ExtraArgs={'ServerSideEncryption': 'AES256'}
             return the remote_key (S3 object key)
  - download: s3_client.download_file(bucket, remote_key, local_path)
  - exists: try head_object, return True/False
  - get_url: generate presigned URL with expiry=3600 seconds

  Remote key format: backups/{database_id}/{YYYY-MM-DD}/{job_id}.sql.gz
```

### 3.7 `worker/executors/base.py`

```
Copilot: Create an abstract base executor class.

class BaseExecutor(ABC):

  def __init__(self, job_payload: dict, storage: BaseStorage):
    self.job = job_payload
    self.storage = storage

  @abstractmethod
  def backup(self) -> dict:
    """
    Execute backup. Return dict:
    {
      "storage_path": str,
      "file_size_bytes": int,
      "checksum": str
    }
    """

  @abstractmethod
  def restore(self) -> bool:
    """Execute restore. Return True on success."""

  def log(self, message: str, level: str = "INFO"):
    """Print structured log line for the worker to capture."""
    print(f"[{level}] [{self.job.get('job_id')}] {message}", flush=True)
```

### 3.8 `worker/executors/postgres_executor.py`

```
Copilot: Implement PostgresExecutor(BaseExecutor).

backup(self) -> dict:
  1. Decrypt password from job payload using Fernet
  2. Build pg_dump command:
       pg_dump
         --host {host}
         --port {port}
         --username {username}
         --dbname {database_name}
         --no-password
         --format=plain
         --file={temp_dump_path}

     Set PGPASSWORD environment variable for the subprocess

  3. Run command using subprocess.run() with:
       - capture_output=True
       - timeout=3600 (1 hour)
       - env={...os.environ, "PGPASSWORD": password}

  4. If return code != 0: raise RuntimeError with stderr

  5. Compress dump file using compress_file() → produces .sql.gz

  6. Build remote_key: f"backups/{database_id}/{date}/{job_id}.sql.gz"

  7. Upload compressed file to storage backend

  8. Compute SHA-256 checksum of compressed file

  9. Clean up temp files

  10. Return { storage_path, file_size_bytes, checksum }

restore(self) -> bool:
  1. Download backup file from storage to temp path
  2. Decompress .sql.gz → .sql file
  3. Verify checksum against stored checksum
  4. Run psql command to restore:
       psql
         --host {target_host}
         --port {target_port}
         --username {target_username}
         --dbname {target_database_name}
         --file={dump_path}
  5. Optionally run a verify query: SELECT 1
  6. Clean up temp files
  7. Return True on success
```

### 3.9 `worker/executors/mongo_executor.py`

```
Copilot: Implement MongoExecutor(BaseExecutor).

backup(self) -> dict:
  1. Decrypt password from payload
  2. Build mongodump command:
       mongodump
         --uri="mongodb://{username}:{password}@{host}:{port}/{database_name}"
         --out={temp_dir}
         --gzip
  3. Run with subprocess.run(), timeout=3600
  4. Compress the output directory into a .tar.gz archive
     (use tarfile module, not a subprocess call)
  5. Upload to storage
  6. Compute checksum
  7. Clean up temp directory
  8. Return { storage_path, file_size_bytes, checksum }

restore(self) -> bool:
  1. Download and decompress the archive
  2. Run mongorestore:
       mongorestore
         --uri="mongodb://{target_username}:{target_password}@{target_host}:{target_port}"
         --nsInclude="{database_name}.*"
         --gzip
         --dir={extracted_dir}
  3. Return True on success
```

### 3.10 `worker/main.py`

```
Copilot: Create worker/main.py — the main worker process.

EXECUTOR FACTORY:
  def get_executor(job_payload, storage) -> BaseExecutor:
    if job_payload["db_type"] == "postgresql":
      return PostgresExecutor(job_payload, storage)
    elif job_payload["db_type"] == "mongodb":
      return MongoExecutor(job_payload, storage)
    else:
      raise ValueError(f"Unsupported db_type: {job_payload['db_type']}")

STORAGE FACTORY:
  def get_storage() -> BaseStorage:
    if STORAGE_BACKEND == "s3":
      return S3Storage(...)
    return LocalStorage(LOCAL_STORAGE_PATH)

UPDATE JOB STATUS:
  def update_job_status(job_id, status, extra_fields={}):
    Open a SQLAlchemy session
    Query BackupJob by id
    Update status and any extra_fields
    Commit

ADD JOB LOG:
  def add_job_log(job_id, message, level="INFO"):
    Open session
    Create BackupJobLog
    Commit

BACKUP WORKER LOOP:
  def process_backup_jobs():
    storage = get_storage()
    redis_client = Redis.from_url(REDIS_URL)
    while True:
      result = redis_client.brpop("backup_jobs", timeout=5)
      if result is None:
        continue
      payload = json.loads(result[1])
      job_id = payload["job_id"]
      try:
        update_job_status(job_id, "RUNNING", {"started_at": datetime.utcnow()})
        add_job_log(job_id, "Backup started")
        executor = get_executor(payload, storage)
        result_data = executor.backup()
        update_job_status(job_id, "SUCCEEDED", {
          "completed_at": datetime.utcnow(),
          "storage_path": result_data["storage_path"],
          "file_size_bytes": result_data["file_size_bytes"],
          "checksum": result_data["checksum"],
        })
        add_job_log(job_id, f"Backup succeeded. File: {result_data['storage_path']}")
      except Exception as e:
        retry_count = payload.get("retry_count", 0) + 1
        if retry_count <= MAX_RETRY_ATTEMPTS:
          update_job_status(job_id, "RETRYING", {"retry_count": retry_count})
          add_job_log(job_id, f"Retrying ({retry_count}/{MAX_RETRY_ATTEMPTS}): {e}", "WARNING")
          time.sleep(RETRY_DELAY_SECONDS)
          payload["retry_count"] = retry_count
          redis_client.lpush("backup_jobs", json.dumps(payload))
        else:
          update_job_status(job_id, "FAILED", {
            "error_message": str(e),
            "completed_at": datetime.utcnow()
          })
          add_job_log(job_id, f"Backup FAILED after {MAX_RETRY_ATTEMPTS} retries: {e}", "ERROR")

RESTORE WORKER LOOP:
  def process_restore_jobs():
    Similar pattern but for restore_jobs queue
    Call executor.restore()
    Update RestoreJob status accordingly

SCHEDULER LOOP (--mode scheduler):
  def run_scheduler():
    Every 60 seconds:
      Query all active BackupSchedules where next_run_at <= now
      For each:
        Publish a backup job to the Redis queue
        Update last_run_at = now
        Calculate and update next_run_at using croniter

ENTRYPOINT:
  if __name__ == "__main__":
    mode = sys.argv[2] if "--mode" in sys.argv else "worker"
    if mode == "scheduler":
      run_scheduler()
    else:
      # Run both backup and restore consumers in threads
      threading.Thread(target=process_backup_jobs, daemon=True).start()
      threading.Thread(target=process_restore_jobs, daemon=True).start()
      while True: time.sleep(1)
```

---

## 💻 PHASE 4 — CLI

### 4.1 `cli/requirements.txt`

```
Copilot: Create cli/requirements.txt:

  typer[all]==0.12.3
  rich==13.7.1
  httpx==0.27.0
  python-dotenv==1.0.1
```

### 4.2 `cli/config.py`

```
Copilot: Create cli/config.py.

Read DBX_API_URL from environment or .env file.
Default to "http://localhost:8000" if not set.

Provide a get_api_url() function.
```

### 4.3 `cli/commands/db.py`

```
Copilot: Create cli/commands/db.py using Typer.

app = typer.Typer(help="Manage registered databases.")

@app.command("register")
def db_register(
  name: str       = typer.Option(..., "--name", "-n", help="Alias for the database"),
  db_type: str    = typer.Option(..., "--type", "-t", help="postgresql or mongodb"),
  host: str       = typer.Option(..., "--host"),
  port: int       = typer.Option(..., "--port"),
  database: str   = typer.Option(..., "--database", "-d", help="Database name to back up"),
  username: str   = typer.Option(..., "--username", "-u"),
  password: str   = typer.Option(..., "--password", "-p", prompt=True, hide_input=True)
):
  """Register a database with the platform."""
  POST to /databases with payload
  Print success with database ID using rich.print
  Print error and exit code 1 on failure

@app.command("list")
def db_list():
  """List all registered databases."""
  GET /databases
  Print as a rich Table with columns:
    ID | Name | Type | Host:Port | Database | Active | Created

@app.command("remove")
def db_remove(
  db_id: str = typer.Argument(..., help="Database ID to remove")
):
  """Remove a registered database."""
  DELETE /databases/{db_id}
  Confirm with typer.confirm() before proceeding
  Print success message
```

### 4.4 `cli/commands/backup.py`

```
Copilot: Create cli/commands/backup.py.

app = typer.Typer(help="Manage database backups.")

@app.command("run")
def backup_run(
  db: str = typer.Option(..., "--db", help="Database name or ID")
):
  """Trigger an on-demand backup."""
  Resolve db name to ID if a name is given (GET /databases, filter by name)
  POST to /backups with { database_id }
  Print job ID and status using rich panel
  Hint: "Run 'dbx job status <job_id>' to monitor progress"

@app.command("list")
def backup_list(
  db: str           = typer.Option(None, "--db"),
  status: str       = typer.Option(None, "--status"),
  limit: int        = typer.Option(20, "--limit")
):
  """List backup jobs."""
  GET /backups with optional query params
  Print rich Table:
    Job ID | Database | Status | Trigger | Size | Created | Completed

@app.command("schedule")
def backup_schedule(
  db: str   = typer.Option(..., "--db"),
  cron: str = typer.Option(..., "--cron", help='Cron expression e.g. "0 2 * * *"')
):
  """Set a cron backup schedule for a database."""
  POST to /backups/schedule
  Print next scheduled run time
```

### 4.5 `cli/commands/restore.py`

```
Copilot: Create cli/commands/restore.py.

app = typer.Typer(help="Restore a database from a backup.")

@app.command("run")
def restore_run(
  backup_id:  str = typer.Option(..., "--backup", "-b", help="Backup job ID to restore from"),
  target_db:  str = typer.Option(..., "--target", "-t", help="Target database name or ID")
):
  """Restore a database from a backup."""
  Warn the user:
    "⚠️  This will OVERWRITE the target database. Are you sure?"
  Confirm with typer.confirm()
  Resolve target_db name to ID
  POST to /restores with { backup_job_id, target_database_id }
  Print restore job ID and status
```

### 4.6 `cli/commands/job.py`

```
Copilot: Create cli/commands/job.py.

app = typer.Typer(help="Monitor backup and restore jobs.")

@app.command("status")
def job_status(
  job_id: str = typer.Argument(...),
  watch:  bool = typer.Option(False, "--watch", "-w",
                              help="Poll every 3s until job completes")
):
  """Check the status of a job."""
  GET /jobs/{job_id}/status
  Print status with colour coding:
    PENDING   → yellow
    RUNNING   → blue
    SUCCEEDED → green
    FAILED    → red
    RETRYING  → orange
  If --watch: poll every 3 seconds and refresh using rich.Live
  Stop watching when status is SUCCEEDED or FAILED

@app.command("logs")
def job_logs(
  job_id: str = typer.Argument(...)
):
  """View logs for a specific job."""
  GET /backups/{job_id}/logs
  Print each log entry with:
    Timestamp | Level (coloured) | Message
```

### 4.7 `cli/main.py`

```
Copilot: Create cli/main.py — the Typer app entrypoint.

import typer
from commands import db, backup, restore, job

app = typer.Typer(
  name="dbx",
  help="DBX — Cloud-Native Database Backup & Recovery Platform",
  no_args_is_help=True,
  rich_markup_mode="rich"
)

app.add_typer(db.app,      name="db")
app.add_typer(backup.app,  name="backup")
app.add_typer(restore.app, name="restore")
app.add_typer(job.app,     name="job")

if __name__ == "__main__":
  app()
```

---

## 🐳 PHASE 5 — DOCKERFILES

### 5.1 `api/Dockerfile`

```dockerfile
Copilot: Create api/Dockerfile.

FROM python:3.11-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 5.2 `worker/Dockerfile`

```dockerfile
Copilot: Create worker/Dockerfile.

FROM python:3.11-slim

WORKDIR /app

# Install PostgreSQL client tools and MongoDB tools
RUN apt-get update && apt-get install -y \
    postgresql-client \
    libpq-dev \
    gcc \
    curl \
    gnupg \
    && curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc \
       | gpg --dearmor -o /usr/share/keyrings/mongodb-server-7.0.gpg \
    && echo "deb [ signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] \
       https://repo.mongodb.org/apt/debian bookworm/mongodb-org/7.0 main" \
       | tee /etc/apt/sources.list.d/mongodb-org-7.0.list \
    && apt-get update && apt-get install -y mongodb-database-tools \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

---

## 🧪 PHASE 6 — TESTS

### 6.1 `tests/conftest.py`

```
Copilot: Create tests/conftest.py with pytest fixtures.

Fixtures needed:

  @pytest.fixture
  def temp_dir(tmp_path):
    return tmp_path

  @pytest.fixture
  def local_storage(tmp_path):
    return LocalStorage(str(tmp_path / "backups"))

  @pytest.fixture
  def sample_backup_payload():
    return {
      "job_id": str(uuid4()),
      "database_id": str(uuid4()),
      "db_type": "postgresql",
      "host": "localhost",
      "port": 5432,
      "database_name": "test_db",
      "username": "test_user",
      "password_encrypted": "<fernet-encrypted-test-password>",
    }
```

### 6.2 `tests/unit/test_compression.py`

```
Copilot: Write unit tests for compress_file and decompress_file.

Tests:
  - test_compress_creates_gz_file: verify .gz file is created
  - test_compressed_file_is_smaller: compare sizes for a text file
  - test_decompress_recovers_original: compress then decompress, compare content
  - test_compress_nonexistent_file_raises: expect FileNotFoundError
```

### 6.3 `tests/unit/test_checksum.py`

```
Copilot: Write unit tests for compute_sha256 and verify_checksum.

Tests:
  - test_compute_returns_64_char_hex: verify length and hex format
  - test_same_file_same_checksum: deterministic output
  - test_verify_correct_checksum_passes
  - test_verify_wrong_checksum_raises_value_error
```

### 6.4 `tests/unit/test_storage.py`

```
Copilot: Write unit tests for LocalStorage.

Tests:
  - test_upload_creates_file
  - test_download_retrieves_correct_content
  - test_exists_returns_true_for_uploaded_file
  - test_exists_returns_false_for_missing_file
  - test_upload_creates_subdirectories
```

---

## 📋 PHASE 7 — ALEMBIC MIGRATIONS

```
Copilot: Set up Alembic for database migrations inside the api/ directory.

Run: alembic init migrations

Edit alembic.ini:
  sqlalchemy.url = read from env variable METADATA_DB_URL

Edit migrations/env.py:
  - Import Base from api/database.py
  - Import all models so Alembic can detect them
  - Set target_metadata = Base.metadata

Create the first migration:
  alembic revision --autogenerate -m "initial_schema"
  alembic upgrade head

Add alembic upgrade head to the api service startup in docker-compose.yml
so migrations run automatically on container start.
```

---

## 📦 PHASE 8 — FINAL WIRING & VALIDATION

### 8.1 Encryption Setup

```
Copilot: In api/config.py, add:
  FERNET_KEY: str  — generate with: Fernet.generate_key().decode()

In api/routers/databases.py:
  - On DatabaseCreate: encrypt password using Fernet(settings.FERNET_KEY)
    before saving to DB
  - Never return the password or password_encrypted in any API response

In worker/executors/postgres_executor.py and mongo_executor.py:
  - Decrypt using Fernet(FERNET_KEY).decrypt(password_encrypted.encode()).decode()
```

### 8.2 `.gitignore`

```
Copilot: Create .gitignore with:
  .env
  .venv/
  __pycache__/
  *.pyc
  backups/
  *.egg-info/
  .pytest_cache/
  dist/
  build/
  *.log
```

### 8.3 `README.md`

```
Copilot: Create README.md with sections:

  # DBX — Cloud-Native Database Backup & Recovery Platform

  ## Quick Start
    1. Clone repo
    2. cp .env.example .env  (fill in values)
    3. docker compose up --build -d
    4. pip install -e ./cli
    5. dbx --help

  ## CLI Reference
    dbx db register --name prod-db --type postgresql --host ...
    dbx backup run --db prod-db
    dbx backup list --db prod-db
    dbx backup schedule --db prod-db --cron "0 2 * * *"
    dbx restore run --backup <job-id> --target staging-db
    dbx job status <job-id> --watch
    dbx job logs <job-id>

  ## Architecture
    (describe the 4-layer architecture briefly)

  ## Environment Variables
    (table of all .env variables with descriptions)
```

---

## ✅ DEVELOPMENT ORDER CHECKLIST

Work through phases in this exact order. Check off each item when done.

```
Phase 0 — Environment
  [ ] .env.example created and .env filled in locally

Phase 1 — Docker Compose
  [ ] docker-compose.yml created
  [ ] docker compose up works (postgres, redis healthy)

Phase 2 — API
  [ ] api/requirements.txt
  [ ] api/config.py
  [ ] api/database.py
  [ ] api/models/database_model.py
  [ ] api/models/job_model.py
  [ ] api/schemas/database_schema.py
  [ ] api/schemas/job_schema.py
  [ ] api/routers/databases.py
  [ ] api/routers/backups.py
  [ ] api/routers/restores.py
  [ ] api/routers/jobs.py
  [ ] api/queue/producer.py
  [ ] api/main.py
  [ ] API starts: curl http://localhost:8000/ returns {"status":"ok"}
  [ ] Swagger UI works: http://localhost:8000/docs

Phase 3 — Worker
  [ ] worker/utils/compression.py
  [ ] worker/utils/checksum.py
  [ ] worker/storage/base.py
  [ ] worker/storage/local_storage.py
  [ ] worker/storage/s3_storage.py
  [ ] worker/executors/base.py
  [ ] worker/executors/postgres_executor.py
  [ ] worker/executors/mongo_executor.py
  [ ] worker/main.py
  [ ] Worker container starts and polls Redis without error

Phase 4 — CLI
  [ ] cli/config.py
  [ ] cli/commands/db.py
  [ ] cli/commands/backup.py
  [ ] cli/commands/restore.py
  [ ] cli/commands/job.py
  [ ] cli/main.py
  [ ] pip install -e ./cli works
  [ ] dbx --help shows all commands

Phase 5 — Dockerfiles
  [ ] api/Dockerfile builds successfully
  [ ] worker/Dockerfile builds (pg_dump and mongodump present in container)

Phase 6 — Tests
  [ ] tests/conftest.py
  [ ] All unit tests pass: pytest tests/unit/

Phase 7 — Migrations
  [ ] Alembic initialized
  [ ] Initial migration created and applied

Phase 8 — End-to-End Validation
  [ ] dbx db register succeeds
  [ ] dbx backup run succeeds (job reaches SUCCEEDED)
  [ ] dbx restore run succeeds
  [ ] Scheduled backup fires automatically
  [ ] All integration tests pass: pytest tests/integration/
```

---

## 🔑 KEY IMPLEMENTATION NOTES FOR COPILOT

```
1. NEVER store plaintext passwords. Always encrypt with Fernet before saving.

2. ALL database operations in the worker must use their OWN SQLAlchemy session
   (not the API session). Open, commit, and close per operation.

3. Subprocess calls for pg_dump / mongodump MUST set timeout=3600 to avoid
   hanging indefinitely on large databases.

4. The PGPASSWORD env variable trick avoids pg_dump prompting for a password.
   Always pass it via the env parameter of subprocess.run(), NOT via command args.

5. All temp files (uncompressed dumps) MUST be cleaned up in a finally block,
   even if the backup or upload fails.

6. The CLI MUST handle HTTP errors from the API gracefully — print the error
   message from the response JSON and exit with code 1. Never show a traceback.

7. Use UUID for all primary keys. Python uuid.uuid4() for generation.

8. The worker retry loop MUST re-queue the job payload (with incremented
   retry_count) to Redis — do NOT call the backup function recursively.

9. rich.print and rich.Table should be used in ALL CLI output for readability.
   Never use plain print() in CLI commands.

10. Every file in worker/ that deals with file I/O should use pathlib.Path
    instead of os.path for modern, readable path handling.
```

---

*End of Copilot Build Instructions — DBX Platform v1.0*