from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.database import SessionLocal, engine
from app.db_schema import ensure_additional_columns
from app.image_utils import get_upload_root
from app.models import Base
from app.routers.categories import router as categories_router
from app.routers.orders import router as orders_router
from app.routers.products import router as products_router
from app.routers.search import router as search_router
from app.routers.tables import router as tables_router
from app.routers.users import router as users_router

app = FastAPI(title="FastAPI Starter")
upload_root = get_upload_root()
app.mount("/uploads", StaticFiles(directory=str(upload_root)), name="uploads")

app.include_router(users_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(search_router)
app.include_router(tables_router)
app.include_router(orders_router)


@app.on_event("startup")
def on_startup() -> None:
    try:
        Base.metadata.create_all(bind=engine)
        ensure_additional_columns()
    except Exception:
        # Allow app startup even if the database is temporarily unavailable.
        pass


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello from FastAPI"}


@app.get("/health")
def health_check() -> dict[str, bool]:
    database_ok = False
    with SessionLocal() as db:
        try:
            db.execute(text("SELECT 1"))
            database_ok = True
        except Exception:
            database_ok = False
    return {"database_connected": database_ok}
