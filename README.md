# FastAPI Starter

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
uvicorn app.main:app --reload
pip install -r requirements.txt
cp .env.example .env
```

## Run

```bash
uvicorn app.main:app --reload --env-file .env
```

## Example API

- `GET /` -> returns a hello message
- `GET /health` -> returns DB connection status
- `GET /search/?q=keyword` -> searches both categories and products

## User CRUD

- `POST /users/`
- `GET /users/`
- `GET /users/{user_id}`
- `PUT /users/{user_id}`
- `DELETE /users/{user_id}`

Create user payload:

```json
{
  "name": "Alice",
  "email": "alice@example.com"
}
```

## Product CRUD

- `POST /products/`
- `GET /products/`
- `GET /products/?category=accessories`
- `GET /products/{product_id}`
- `PUT /products/{product_id}`
- `PUT /products/{product_id}/image` (multipart/form-data with `image` file)
- `DELETE /products/{product_id}`

Create product payload:

```json
{
  "name": "Laptop",
  "description": "14-inch model",
  "category": "electronics",
  "price": 1299.99,
  "stock": 10,
  "image_url": "https://example.com/images/laptop.jpg"
}
```

## Category CRUD

- `POST /categories/`
- `GET /categories/`
- `GET /categories/{category_id}`
- `PUT /categories/{category_id}`
- `PUT /categories/{category_id}/image` (multipart/form-data with `image` file)
- `DELETE /categories/{category_id}`

Create category payload:

```json
{
  "name": "accessories",
  "description": "Computer and desk accessories",
  "image_url": "https://example.com/images/accessories.jpg"
}
```

Open docs at: `http://127.0.0.1:8000/docs`

`image_url` values returned by the API are display URLs. If a stored value is a local path
(for uploads), the API prepends `PUBLIC_BASE_URL` (default `http://127.0.0.1:8000`).

## Mock Data

Mock datasets are in:
- `app/mock_data.py`

Seed mock users, categories, and products into Postgres:

```bash
python -m app.seed_data
```

If auth fails, update `.env` with your real Postgres credentials or set:

```bash
DATABASE_URL=postgresql://<user>:<password>@localhost:5432/<db>
```
# Order-System-Backend
