#!/usr/bin/env python
"""Initialize database tables."""
import os
import sys

# Set environment to Docker paths if needed
os.environ.setdefault("METADATA_DB_URL", "postgresql://dbx_user:dbx_pass@postgres_meta:5432/dbx_metadata")

from api.database import Base, engine
from api.models import database_model, job_model

print("Creating all tables...")
try:
    Base.metadata.create_all(bind=engine)
    print("✓ Database initialized successfully")
    sys.exit(0)
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
