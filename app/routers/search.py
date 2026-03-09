from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_utils import build_display_image_url
from app.models import Category, Product
from app.schemas import SearchResponse

router = APIRouter(prefix="/search", tags=["Search"])


def _serialize_category(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "description": category.description,
        "image_url": build_display_image_url(category.image_url),
        "created_at": category.created_at,
    }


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


@router.get("/", response_model=SearchResponse)
def search_categories_and_products(
    q: str = Query(min_length=1, max_length=150),
    db: Session = Depends(get_db),
) -> dict:
    normalized = q.strip().lower()
    pattern = f"%{normalized}%"

    categories = (
        db.query(Category)
        .filter(
            or_(
                func.lower(Category.name).like(pattern),
                func.lower(func.coalesce(Category.description, "")).like(pattern),
            )
        )
        .order_by(Category.id.asc())
        .all()
    )
    products = (
        db.query(Product)
        .filter(
            or_(
                func.lower(Product.name).like(pattern),
                func.lower(func.coalesce(Product.description, "")).like(pattern),
                func.lower(Product.category).like(pattern),
            )
        )
        .order_by(Product.id.asc())
        .all()
    )

    return {
        "query": q,
        "categories": [_serialize_category(category) for category in categories],
        "products": [_serialize_product(product) for product in products],
    }
