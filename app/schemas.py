from datetime import datetime

from pydantic import BaseModel, EmailStr, Field
try:
    from pydantic import ConfigDict as PydanticConfigDict
except ImportError:  # Pydantic v1
    PydanticConfigDict = None


class UserBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None


class UserResponse(UserBase):
    id: int
    created_at: datetime

    if PydanticConfigDict is not None:
        model_config = PydanticConfigDict(from_attributes=True)
    else:
        class Config:
            orm_mode = True


class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    image_url: str | None = Field(default=None, max_length=500)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    image_url: str | None = Field(default=None, max_length=500)


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime

    if PydanticConfigDict is not None:
        model_config = PydanticConfigDict(from_attributes=True)
    else:
        class Config:
            orm_mode = True


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    category: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    image_url: str | None = Field(default=None, max_length=500)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=500)


class ProductResponse(ProductBase):
    id: int
    created_at: datetime

    if PydanticConfigDict is not None:
        model_config = PydanticConfigDict(from_attributes=True)
    else:
        class Config:
            orm_mode = True


class SearchResponse(BaseModel):
    query: str
    categories: list[CategoryResponse]
    products: list[ProductResponse]


class RestaurantTableCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class RestaurantTableResponse(BaseModel):
    id: int
    name: str
    code: str
    is_active: bool
    qr_url: str
    created_at: datetime

    if PydanticConfigDict is not None:
        model_config = PydanticConfigDict(from_attributes=True)
    else:
        class Config:
            orm_mode = True


class TableValidationResponse(BaseModel):
    valid: bool
    table_code: str
    table_name: str | None
    message: str


class OrderItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1)


class OrderCreate(BaseModel):
    table_code: str = Field(min_length=4, max_length=64)
    items: list[OrderItemCreate] = Field(min_items=1)
    notes: str | None = Field(default=None, max_length=500)


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    line_total: float

    if PydanticConfigDict is not None:
        model_config = PydanticConfigDict(from_attributes=True)
    else:
        class Config:
            orm_mode = True


class InvoiceResponse(BaseModel):
    invoice_number: str
    order_id: int
    table_name: str
    subtotal: float
    tax_amount: float
    service_charge: float
    total: float


class OrderResponse(BaseModel):
    id: int
    table_id: int
    table_name: str
    status: str
    notes: str | None
    subtotal: float
    tax_amount: float
    service_charge: float
    total: float
    invoice_number: str
    items: list[OrderItemResponse]
    created_at: datetime


class OrderStatusUpdate(BaseModel):
    status: str = Field(min_length=3, max_length=30)
