from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_utils import get_public_base_url
from app.models import RestaurantTable
from app.schemas import RestaurantTableCreate, RestaurantTableResponse

router = APIRouter(prefix="/tables", tags=["Tables"])


def _build_qr_url(table_code: str) -> str:
    # QR payload should point to a menu URL that includes table identity.
    return f"{get_public_base_url()}/menu?table={table_code}"


def _serialize_table(table: RestaurantTable) -> dict:
    return {
        "id": table.id,
        "name": table.name,
        "code": table.code,
        "is_active": table.is_active,
        "qr_url": _build_qr_url(table.code),
        "created_at": table.created_at,
    }


@router.post("/", response_model=RestaurantTableResponse, status_code=status.HTTP_201_CREATED)
def create_table(payload: RestaurantTableCreate, db: Session = Depends(get_db)) -> dict:
    name = payload.name.strip()
    existing = db.query(RestaurantTable).filter(RestaurantTable.name == name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Table name already exists")

    table = RestaurantTable(name=name, code=uuid4().hex[:12], is_active=True)
    db.add(table)
    db.commit()
    db.refresh(table)
    return _serialize_table(table)


@router.get("/", response_model=list[RestaurantTableResponse])
def list_tables(db: Session = Depends(get_db)) -> list[dict]:
    tables = db.query(RestaurantTable).order_by(RestaurantTable.id.asc()).all()
    return [_serialize_table(table) for table in tables]
