from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.database import get_db
from api.models.database_model import RegisteredDatabase
from api.schemas.database_schema import DatabaseCreate, DatabaseResponse
from api.services.database_service import encrypt_password, decrypt_password
import uuid

router = APIRouter(prefix="/databases", tags=["Databases"])


@router.post("", response_model=DatabaseResponse, status_code=status.HTTP_201_CREATED)
def register_database(db_req: DatabaseCreate, db: Session = Depends(get_db)):
    """Register a new database."""
    # Check if name already exists
    existing = db.query(RegisteredDatabase).filter(RegisteredDatabase.name == db_req.name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Database name already exists")

    # Encrypt password
    encrypted_pwd = encrypt_password(db_req.password)

    # Create database record
    db_model = RegisteredDatabase(
        id=uuid.uuid4(),
        name=db_req.name,
        db_type=db_req.db_type,
        host=db_req.host,
        port=db_req.port,
        database_name=db_req.database_name,
        username=db_req.username,
        password_encrypted=encrypted_pwd,
    )
    db.add(db_model)
    db.commit()
    db.refresh(db_model)
    return db_model


@router.get("", response_model=list[DatabaseResponse])
def list_databases(db: Session = Depends(get_db)):
    """List all active registered databases."""
    return db.query(RegisteredDatabase).filter(RegisteredDatabase.is_active == True).all()


@router.get("/{db_id}", response_model=DatabaseResponse)
def get_database(db_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get a specific database by ID."""
    db_model = db.query(RegisteredDatabase).filter(RegisteredDatabase.id == db_id).first()
    if not db_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")
    return db_model


@router.delete("/{db_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_database(db_id: uuid.UUID, db: Session = Depends(get_db)):
    """Soft-delete a database (set is_active=False)."""
    db_model = db.query(RegisteredDatabase).filter(RegisteredDatabase.id == db_id).first()
    if not db_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")
    db_model.is_active = False
    db.commit()
