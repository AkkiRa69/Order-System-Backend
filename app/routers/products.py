from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_utils import build_display_image_url, save_image_bytes
from app.models import Category, Product
from app.schemas import ProductCreate, ProductResponse, ProductUpdate

router = APIRouter(prefix="/products", tags=["Products"])

def _to_dict(model, exclude_unset: bool = False) -> dict:
    if hasattr(model, "model_dump"):
        return model.model_dump(exclude_unset=exclude_unset)
    return model.dict(exclude_unset=exclude_unset)


def _category_exists(db: Session, category_name: str) -> bool:
    return (
        db.query(Category)
        .filter(func.lower(Category.name) == category_name.strip().lower())
        .first()
        is not None
    )


def _serialize_product(product: Product) -> dict:
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "category": product.category,
        "price": product.price,
        "stock": product.stock,
        "image_url": build_display_image_url(product.image_url),
        "created_at": product.created_at,
    }


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> dict:
    if not _category_exists(db, payload.category):
        raise HTTPException(status_code=400, detail="Category does not exist")

    payload_data = _to_dict(payload)
    payload_data["category"] = payload_data["category"].strip()
    product = Product(**payload_data)
    db.add(product)
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.get("/", response_model=list[ProductResponse])
def list_products(
    category: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(Product)
    if category:
        query = query.filter(func.lower(Product.category) == category.lower())
    products = query.order_by(Product.id.asc()).all()
    return [_serialize_product(product) for product in products]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return _serialize_product(product)


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    updates = _to_dict(payload, exclude_unset=True)
    if "category" in updates:
        if not _category_exists(db, updates["category"]):
            raise HTTPException(status_code=400, detail="Category does not exist")
        updates["category"] = updates["category"].strip()

    for field, value in updates.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.put("/{product_id}/image", response_model=ProductResponse)
@router.put("/{product_id}/image/", response_model=ProductResponse, include_in_schema=False)
async def update_product_image(
    product_id: int,
    request: Request,
    image: Optional[UploadFile] = File(default=None),
    file: Optional[UploadFile] = File(default=None),
    filename: str | None = Query(default=None, min_length=1, max_length=255),
    db: Session = Depends(get_db),
) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    content_type = request.headers.get("content-type", "")
    image_data = b""
    file_name = filename or "upload.bin"
    image_content_type: str | None = None

    if "multipart/form-data" in content_type:
        upload_obj = image or file
        if upload_obj is None:
            form = await request.form()
            upload_obj = form.get("upload")
        if upload_obj is not None and hasattr(upload_obj, "filename") and hasattr(upload_obj, "read"):
            file_name = getattr(upload_obj, "filename", None) or file_name
            image_content_type = getattr(upload_obj, "content_type", None)
            image_data = await upload_obj.read()
        else:
            # Some clients send raw bytes while still tagging multipart.
            image_data = await request.body()
            image_content_type = None
    else:
        image_data = await request.body()
        image_content_type = content_type or None

    product.image_url = save_image_bytes(
        data=image_data,
        filename=file_name,
        subdir="products",
        content_type=image_content_type,
    )
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)) -> None:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()
