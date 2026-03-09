from io import BytesIO
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_utils import get_public_base_url
from app.models import RestaurantTable
from app.schemas import RestaurantTableCreate, RestaurantTableResponse, TableValidationResponse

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


@router.get("/validate/{table_code}", response_model=TableValidationResponse)
def validate_table_code(table_code: str, db: Session = Depends(get_db)) -> dict:
    code = table_code.strip()
    table = db.query(RestaurantTable).filter(RestaurantTable.code == code).first()
    if not table:
        return {
            "valid": False,
            "table_code": code,
            "table_name": None,
            "message": "Table QR is invalid",
        }
    if not table.is_active:
        return {
            "valid": False,
            "table_code": code,
            "table_name": table.name,
            "message": "Table is inactive",
        }
    return {
        "valid": True,
        "table_code": table.code,
        "table_name": table.name,
        "message": "Table QR is valid",
    }


@router.get("/qr/{table_code}")
def generate_table_qr(table_code: str, db: Session = Depends(get_db)) -> StreamingResponse:
    code = table_code.strip()
    table = db.query(RestaurantTable).filter(RestaurantTable.code == code).first()
    if not table:
        raise HTTPException(status_code=404, detail="Table not found")

    try:
        import qrcode
    except ImportError as exc:
        raise HTTPException(
            status_code=500,
            detail="QR generator dependency is missing. Install qrcode[pil].",
        ) from exc

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    # Keep QR payload as table code so scanner can validate directly.
    qr.add_data(code)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")

    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    safe_code = "".join(char if char.isalnum() or char in "-_" else "_" for char in code)
    return StreamingResponse(
        output,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="table-{safe_code}.png"'},
    )
