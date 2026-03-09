import os
import sys
import tempfile
from pathlib import Path

TEST_DB_PATH = Path(tempfile.gettempdir()) / "big_cart_test_products.db"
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


def _create_category(client: TestClient, name: str) -> None:
    response = client.post(
        "/categories/",
        json={"name": name, "description": f"{name} category"},
    )
    assert response.status_code == 201


def test_update_product_image_file_returns_display_url() -> None:
    _reset_db()

    with TestClient(main.app) as client:
        _create_category(client, "audio")
        create_product = client.post(
            "/products/",
            json={
                "name": "Speaker",
                "description": "Portable speaker",
                "category": "audio",
                "price": 49.99,
                "stock": 20,
            },
        )
        product_id = create_product.json()["id"]
        image_response = client.put(
            f"/products/{product_id}/image",
            files={"image": ("speaker.jpg", b"fake-image-binary", "image/jpeg")},
        )
        get_response = client.get(f"/products/{product_id}")

    assert create_product.status_code == 201
    assert image_response.status_code == 200
    assert get_response.status_code == 200

    image_url = image_response.json()["image_url"]
    assert image_url.startswith("http://testserver/uploads/products/")
    assert get_response.json()["image_url"] == image_url
