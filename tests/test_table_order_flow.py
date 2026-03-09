import os
import sys
import tempfile
from pathlib import Path

import pytest

TEST_DB_PATH = Path(tempfile.gettempdir()) / "big_cart_test_table_orders.db"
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


def test_end_to_end_table_order_invoice_flow() -> None:
    _reset_db()

    with TestClient(main.app) as client:
        create_category = client.post(
            "/categories/",
            json={"name": "food", "description": "Food category"},
        )
        create_product = client.post(
            "/products/",
            json={
                "name": "Fried Rice",
                "description": "Rice with vegetables",
                "category": "food",
                "price": 4.5,
                "stock": 20,
            },
        )
        create_table = client.post("/tables/", json={"name": "Table 1"})
        validate_table = client.get(f"/tables/validate/{create_table.json()['code']}")
        validate_invalid_table = client.get("/tables/validate/not-a-valid-code")

        table_code = create_table.json()["code"]
        create_order = client.post(
            "/orders/",
            json={
                "table_code": table_code,
                "items": [{"product_id": create_product.json()["id"], "quantity": 2}],
                "notes": "Less spicy",
            },
        )
        order_id = create_order.json()["id"]
        all_orders = client.get("/orders/")
        pending_orders = client.get("/orders/pending")
        update_status = client.patch(f"/orders/{order_id}/status", json={"status": "served"})
        invoice = client.get(f"/orders/{order_id}/invoice")
        product_after = client.get(f"/products/{create_product.json()['id']}")

    assert create_category.status_code == 201
    assert create_product.status_code == 201
    assert create_table.status_code == 201
    assert validate_table.status_code == 200
    assert validate_invalid_table.status_code == 200
    assert create_order.status_code == 201
    assert all_orders.status_code == 200
    assert pending_orders.status_code == 200
    assert update_status.status_code == 200
    assert invoice.status_code == 200
    assert product_after.status_code == 200

    table_body = create_table.json()
    assert table_body["qr_url"] == f"http://testserver/menu?table={table_body['code']}"
    assert validate_table.json()["valid"] is True
    assert validate_table.json()["table_name"] == "Table 1"
    assert validate_invalid_table.json()["valid"] is False

    order_body = create_order.json()
    assert order_body["status"] == "pending"
    assert order_body["subtotal"] == 9.0
    assert order_body["tax_amount"] == 0.9
    assert order_body["service_charge"] == 0.45
    assert order_body["total"] == 10.35
    assert len(order_body["items"]) == 1
    assert order_body["invoice_number"].startswith("INV-")
    assert len(all_orders.json()) == 1
    assert all_orders.json()[0]["id"] == order_id

    pending_body = pending_orders.json()
    assert len(pending_body) == 1
    assert pending_body[0]["id"] == order_id

    updated_body = update_status.json()
    assert updated_body["status"] == "served"

    invoice_body = invoice.json()
    assert invoice_body["order_id"] == order_id
    assert invoice_body["table_name"] == "Table 1"
    assert invoice_body["total"] == 10.35

    assert product_after.json()["stock"] == 18


def test_generate_table_qr_png() -> None:
    pytest.importorskip("qrcode")
    _reset_db()

    with TestClient(main.app) as client:
        create_table = client.post("/tables/", json={"name": "Table A"})
        table_code = create_table.json()["code"]
        qr_response = client.get(f"/tables/qr/{table_code}")

    assert create_table.status_code == 201
    assert qr_response.status_code == 200
    assert qr_response.headers["content-type"].startswith("image/png")
    assert len(qr_response.content) > 0
