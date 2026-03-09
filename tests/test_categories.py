import os
import sys
import tempfile
from pathlib import Path

# Force a local SQLite database for tests before importing app modules.
TEST_DB_PATH = Path(tempfile.gettempdir()) / "big_cart_test_categories.db"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["PUBLIC_BASE_URL"] = "http://testserver"
os.environ["UPLOAD_DIR"] = str(Path(tempfile.gettempdir()) / "big_cart_uploads")

from fastapi.testclient import TestClient

import app.main as main
from app.database import SessionLocal, engine
from app.mock_data import MOCK_CATEGORIES
from app.models import Base, Category
from app.seed_data import seed_categories


# Avoid running DB-specific ALTER statements during startup in tests.
main.ensure_additional_columns = lambda: None


def _reset_db() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_create_category_with_image_url() -> None:
    _reset_db()

    payload = {
        "name": "gaming",
        "description": "Gaming gear",
        "image_url": "https://example.com/images/gaming.jpg",
    }

    with TestClient(main.app) as client:
        response = client.post("/categories/", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == payload["name"]
    assert body["description"] == payload["description"]
    assert body["image_url"] == payload["image_url"]


def test_list_and_get_categories_return_image_url() -> None:
    _reset_db()

    payload = {
        "name": "audio",
        "description": "Audio devices",
        "image_url": "https://example.com/images/audio.jpg",
    }

    with TestClient(main.app) as client:
        create_response = client.post("/categories/", json=payload)
        created = create_response.json()

        list_response = client.get("/categories/")
        get_response = client.get(f"/categories/{created['id']}")

    assert create_response.status_code == 201
    assert list_response.status_code == 200
    assert get_response.status_code == 200

    listed = list_response.json()
    assert len(listed) == 1
    assert listed[0]["image_url"] == payload["image_url"]
    assert get_response.json()["image_url"] == payload["image_url"]


def test_update_only_image_url() -> None:
    _reset_db()

    create_payload = {
        "name": "wearables",
        "description": "Smart wearables",
        "image_url": "https://example.com/images/wearables-old.jpg",
    }
    update_payload = {
        "image_url": "https://example.com/images/wearables-new.jpg",
    }

    with TestClient(main.app) as client:
        create_response = client.post("/categories/", json=create_payload)
        category_id = create_response.json()["id"]

        update_response = client.put(f"/categories/{category_id}", json=update_payload)

    assert create_response.status_code == 201
    assert update_response.status_code == 200
    body = update_response.json()
    assert body["name"] == create_payload["name"]
    assert body["description"] == create_payload["description"]
    assert body["image_url"] == update_payload["image_url"]


def test_create_category_without_image_url_returns_null() -> None:
    _reset_db()

    payload = {
        "name": "stationery",
        "description": "Pens and notebooks",
    }

    with TestClient(main.app) as client:
        response = client.post("/categories/", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == payload["name"]
    assert body["image_url"] is None


def test_seed_categories_is_idempotent_and_updates_image_url() -> None:
    _reset_db()

    first_inserted = seed_categories()
    second_inserted = seed_categories()

    with SessionLocal() as db:
        categories = db.query(Category).order_by(Category.name.asc()).all()

    assert first_inserted == len(MOCK_CATEGORIES)
    assert second_inserted == 0
    assert len(categories) == len(MOCK_CATEGORIES)

    expected_by_name = {item["name"]: item.get("image_url") for item in MOCK_CATEGORIES}
    for category in categories:
        assert category.image_url == expected_by_name[category.name]


def test_update_category_image_file_returns_display_url() -> None:
    _reset_db()

    with TestClient(main.app) as client:
        create_response = client.post(
            "/categories/",
            json={"name": "camera", "description": "Camera gear"},
        )
        category_id = create_response.json()["id"]
        image_response = client.put(
            f"/categories/{category_id}/image",
            files={"image": ("camera.png", b"fake-image-binary", "image/png")},
        )

    assert create_response.status_code == 201
    assert image_response.status_code == 200
    body = image_response.json()
    assert body["image_url"].startswith("http://testserver/uploads/categories/")
