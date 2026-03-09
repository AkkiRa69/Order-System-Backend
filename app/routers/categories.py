from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_utils import build_display_image_url, save_image_bytes
from app.models import Category, Product
from app.schemas import CategoryCreate, CategoryResponse, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["Categories"])


def _to_dict(model, exclude_unset: bool = False) -> dict:
    if hasattr(model, "model_dump"):
        return model.model_dump(exclude_unset=exclude_unset)
    return model.dict(exclude_unset=exclude_unset)


def _normalize(value: str) -> str:
    return value.strip().lower()


def _serialize_category(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "description": category.description,
        "image_url": build_display_image_url(category.image_url),
        "created_at": category.created_at,
    }


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> dict:
    existing = (
        db.query(Category)
        .filter(func.lower(Category.name) == _normalize(payload.name))
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists")

    category = Category(
        name=payload.name.strip(),
        description=payload.description,
        image_url=payload.image_url,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return _serialize_category(category)


@router.get("/", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)) -> list[dict]:
    categories = db.query(Category).order_by(Category.id.asc()).all()
    return [_serialize_category(category) for category in categories]


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)) -> dict:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return _serialize_category(category)


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, payload: CategoryUpdate, db: Session = Depends(get_db)) -> dict:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    updates = _to_dict(payload, exclude_unset=True)
    old_name = category.name

    if "name" in updates:
        new_name = updates["name"].strip()
        existing = (
            db.query(Category)
            .filter(func.lower(Category.name) == _normalize(new_name), Category.id != category_id)
            .first()
        )
        if existing:
            raise HTTPException(status_code=400, detail="Category already exists")
        updates["name"] = new_name

    for field, value in updates.items():
        setattr(category, field, value)

    if "name" in updates:
        db.query(Product).filter(func.lower(Product.category) == _normalize(old_name)).update(
            {Product.category: updates["name"]}, synchronize_session=False
        )

    db.commit()
    db.refresh(category)
    return _serialize_category(category)


@router.put("/{category_id}/image", response_model=CategoryResponse)
@router.put("/{category_id}/image/", response_model=CategoryResponse, include_in_schema=False)
async def update_category_image(
    category_id: int,
    request: Request,
    image: Optional[UploadFile] = File(default=None),
    file: Optional[UploadFile] = File(default=None),
    filename: str | None = Query(default=None, min_length=1, max_length=255),
    db: Session = Depends(get_db),
) -> dict:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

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

    category.image_url = save_image_bytes(
        data=image_data,
        filename=file_name,
        subdir="categories",
        content_type=image_content_type,
    )
    db.commit()
    db.refresh(category)
    return _serialize_category(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)) -> None:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    in_use = (
        db.query(Product)
        .filter(func.lower(Product.category) == _normalize(category.name))
        .first()
    )
    if in_use:
        raise HTTPException(status_code=400, detail="Category is in use by products")

    db.delete(category)
    db.commit()
