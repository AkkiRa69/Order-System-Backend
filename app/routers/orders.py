from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Order, OrderItem, Product, RestaurantTable
from app.schemas import InvoiceResponse, OrderCreate, OrderResponse, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])

TAX_RATE = 0.1
SERVICE_CHARGE_RATE = 0.05
VALID_ORDER_STATUSES = {"pending", "confirmed", "preparing", "served", "paid", "cancelled"}
KITCHEN_QUEUE_STATUSES = {"pending", "confirmed", "preparing"}


def _build_invoice_number() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"INV-{stamp}-{uuid4().hex[:6].upper()}"


def _serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "table_id": order.table_id,
        "table_name": order.table.name,
        "status": order.status,
        "notes": order.notes,
        "subtotal": order.subtotal,
        "tax_amount": order.tax_amount,
        "service_charge": order.service_charge,
        "total": order.total,
        "invoice_number": order.invoice_number,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            }
            for item in order.items
        ],
        "created_at": order.created_at,
    }


@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> dict:
    table = (
        db.query(RestaurantTable)
        .filter(RestaurantTable.code == payload.table_code.strip(), RestaurantTable.is_active.is_(True))
        .first()
    )
    if not table:
        raise HTTPException(status_code=404, detail="Table not found or inactive")

    product_ids = list({item.product_id for item in payload.items})
    products = db.query(Product).filter(Product.id.in_(product_ids)).all()
    product_map = {product.id: product for product in products}
    missing_ids = [product_id for product_id in product_ids if product_id not in product_map]
    if missing_ids:
        raise HTTPException(status_code=400, detail=f"Products not found: {missing_ids}")

    line_items: list[dict] = []
    subtotal = 0.0
    for item in payload.items:
        product = product_map[item.product_id]
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for product '{product.name}'",
            )

        line_total = round(product.price * item.quantity, 2)
        subtotal += line_total
        line_items.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "quantity": item.quantity,
                "unit_price": product.price,
                "line_total": line_total,
            }
        )
        product.stock -= item.quantity

    subtotal = round(subtotal, 2)
    tax_amount = round(subtotal * TAX_RATE, 2)
    service_charge = round(subtotal * SERVICE_CHARGE_RATE, 2)
    total = round(subtotal + tax_amount + service_charge, 2)

    order = Order(
        table_id=table.id,
        status="pending",
        notes=payload.notes,
        subtotal=subtotal,
        tax_amount=tax_amount,
        service_charge=service_charge,
        total=total,
        invoice_number=_build_invoice_number(),
    )
    db.add(order)
    db.flush()

    for line_item in line_items:
        db.add(OrderItem(order_id=order.id, **line_item))

    db.commit()
    db.refresh(order)
    hydrated_order = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .filter(Order.id == order.id)
        .first()
    )
    return _serialize_order(hydrated_order)


@router.get("/", response_model=list[OrderResponse])
def list_all_orders(db: Session = Depends(get_db)) -> list[dict]:
    orders = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .order_by(Order.id.desc())
        .all()
    )
    return [_serialize_order(order) for order in orders]


@router.get("/pending", response_model=list[OrderResponse])
def list_pending_orders(db: Session = Depends(get_db)) -> list[dict]:
    orders = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .filter(Order.status.in_(KITCHEN_QUEUE_STATUSES))
        .order_by(Order.id.asc())
        .all()
    )
    return [_serialize_order(order) for order in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)) -> dict:
    order = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return _serialize_order(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, payload: OrderStatusUpdate, db: Session = Depends(get_db)) -> dict:
    order = (
        db.query(Order)
        .options(joinedload(Order.table), joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    requested_status = payload.status.strip().lower()
    if requested_status not in VALID_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status: {payload.status}")

    order.status = requested_status
    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.get("/{order_id}/invoice", response_model=InvoiceResponse)
def get_invoice(order_id: int, db: Session = Depends(get_db)) -> dict:
    order = (
        db.query(Order)
        .options(joinedload(Order.table))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "invoice_number": order.invoice_number,
        "order_id": order.id,
        "table_name": order.table.name,
        "subtotal": order.subtotal,
        "tax_amount": order.tax_amount,
        "service_charge": order.service_charge,
        "total": order.total,
    }
