import os
import sys
import tempfile
from pathlib import Path

TEST_DB_PATH = Path(tempfile.gettempdir()) / "big_cart_test_search.db"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["PUBLIC_BASE_URL"] = "http://testserver"
os.environ["UPLOAD_DIR"] = str(Path(tempfile.gettempdir()) / "big_cart_uploads")

from fastapi.testclient import TestClient

import app.main as main
from app.database import engine
from app.models import Base

main.ensure_additional_columns = lambda: None


def _reset_db() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_search_returns_categories_and_products() -> None:
    _reset_db()

    with TestClient(main.app) as client:
        create_category_1 = client.post(
            "/categories/",
            json={"name": "audio", "description": "Audio devices"},
        )
        create_category_2 = client.post(
            "/categories/",
            json={"name": "fruit", "description": "Fresh fruits"},
        )
        create_product_1 = client.post(
            "/products/",
            json={
                "name": "Headphones",
                "description": "Noise cancelling",
                "category": "audio",
                "price": 99.0,
                "stock": 10,
            },
        )
        create_product_2 = client.post(
            "/products/",
            json={
                "name": "Banana",
                "description": "Sweet yellow banana",
                "category": "fruit",
                "price": 0.8,
                "stock": 100,
            },
        )
        response = client.get("/search/", params={"q": "aud"})

    assert create_category_1.status_code == 201
    assert create_category_2.status_code == 201
    assert create_product_1.status_code == 201
    assert create_product_2.status_code == 201
    assert response.status_code == 200

    body = response.json()
    assert body["query"] == "aud"
    assert len(body["categories"]) == 1
    assert body["categories"][0]["name"] == "audio"
    assert len(body["products"]) == 1
    assert body["products"][0]["name"] == "Headphones"


def test_search_returns_empty_lists_when_no_match() -> None:
    _reset_db()

    with TestClient(main.app) as client:
        client.post(
            "/categories/",
            json={"name": "stationery", "description": "Office supplies"},
        )
        response = client.get("/search/", params={"q": "non-existent-keyword"})

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "non-existent-keyword"
    assert body["categories"] == []
    assert body["products"] == []
