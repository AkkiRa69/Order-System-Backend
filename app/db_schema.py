from sqlalchemy import text

from app.database import engine


def ensure_additional_columns() -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE products "
                "ADD COLUMN IF NOT EXISTS image_url VARCHAR(500)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE products "
                "ADD COLUMN IF NOT EXISTS category VARCHAR(100) DEFAULT 'general'"
            )
        )
        conn.execute(
            text(
                "UPDATE products SET category = 'general' "
                "WHERE category IS NULL OR category = ''"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE categories "
                "ADD COLUMN IF NOT EXISTS image_url VARCHAR(500)"
            )
        )


def ensure_product_columns() -> None:
    # Backward-compatible wrapper for existing imports/calls.
    ensure_additional_columns()
