from app.database import Base, SessionLocal, engine
from app.db_schema import ensure_additional_columns
from app.mock_data import MOCK_CATEGORIES, MOCK_PRODUCTS, MOCK_USERS
from app.models import Category, Product, User
from sqlalchemy.exc import OperationalError


def seed_users() -> int:
    inserted = 0
    with SessionLocal() as db:
        for item in MOCK_USERS:
            exists = db.query(User).filter(User.email == item["email"]).first()
            if exists:
                continue
            db.add(User(name=item["name"], email=item["email"]))
            inserted += 1
        db.commit()
    return inserted


def seed_categories() -> int:
    inserted = 0
    with SessionLocal() as db:
        for item in MOCK_CATEGORIES:
            exists = db.query(Category).filter(Category.name == item["name"]).first()
            if exists:
                exists.description = item.get("description")
                exists.image_url = item.get("image_url")
                continue
            db.add(
                Category(
                    name=item["name"],
                    description=item.get("description"),
                    image_url=item.get("image_url"),
                )
            )
            inserted += 1
        db.commit()
    return inserted


def seed_products() -> int:
    inserted = 0
    with SessionLocal() as db:
        for item in MOCK_PRODUCTS:
            exists = db.query(Product).filter(Product.name == item["name"]).first()
            if exists:
                exists.description = item["description"]
                exists.category = item["category"]
                exists.price = item["price"]
                exists.stock = item["stock"]
                exists.image_url = item.get("image_url")
                continue
            db.add(
                Product(
                    name=item["name"],
                    description=item["description"],
                    category=item["category"],
                    price=item["price"],
                    stock=item["stock"],
                    image_url=item.get("image_url"),
                )
            )
            inserted += 1
        db.commit()
    return inserted


def run_seed() -> None:
    try:
        Base.metadata.create_all(bind=engine)
        ensure_additional_columns()
        users_count = seed_users()
        categories_count = seed_categories()
        products_count = seed_products()
        print(f"Inserted users: {users_count}")
        print(f"Inserted categories: {categories_count}")
        print(f"Inserted products: {products_count}")
    except OperationalError as exc:
        print("Database connection failed.")
        print("Check POSTGRES_USER/POSTGRES_PASSWORD/POSTGRES_DB in .env or set DATABASE_URL.")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    run_seed()
