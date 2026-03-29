# High-Throughput Inventory Tracker

FastAPI backend for a flash-sale inventory system with:

- Atomic Redis `DECR` to prevent overselling
- FastAPI API server for purchase requests
- Structured logging so you can trace the workflow

---

## Architecture

```
    ┌─────────┐  ┌─────────┐  ┌─────────┐         ┌─────────┐
    │ Client1 │  │ Client2 │  │ Client3 │  . . .  │ClientN  │
    └────┬────┘  └────┬────┘  └────┬────┘         └────┬────┘
      │            │            │                    │
      │       POST /buy    POST /buy            POST /buy
      │            │            │                    │
      └────────────────────────┬────────────────────┘
                ▼
        ┌──────────────────────────────┐
        │         FastAPI App          │
        │      API Server (Uvicorn)    │
        └──────────────┬───────────────┘
              │
            DECR / INCR
              │
              ▼
        ┌──────────────────────────────┐
        │         Redis Cache          │
        │  Key: inventory:flash_sale   │
        │  Atomic inventory counter    │
        └──────────────────────────────┘
```

Concurrency control formula:

```python
new_stock = DECR("inventory:flash_sale")   # atomic
if new_stock >= 0:
    # purchase succeeded
else:
    INCR("inventory:flash_sale")           # undo over-decrement
    # out of stock
```

---

## Project Structure and What Each File Does

```
HighThroughputInventoryTracker/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entrypoint, lifespan, router registration
│   ├── config.py            # Reads .env and exposes Redis URL, inventory key, port
│   ├── redis_client.py      # Async Redis connection init/close/get
│   ├── schemas.py           # Pydantic request/response models
│   ├── services/
│   │   ├── __init__.py
│   │   └── inventory.py     # Core business logic (DECR, rollback, stock queries)
│   ├── routes/
│   │   ├── __init__.py
│   │   └── inventory.py     # API endpoints (/buy, /stock, /init)
│   └── utils/
│       ├── __init__.py
│       └── logger.py        # Structured logging format and logger factory
├── scripts/
│   ├── init_inventory.py    # CLI to initialize Redis stock before the sale
│   └── load_test.py         # Simulate 1000+ concurrent users buying items
├── .env                     # Environment variable config
├── requirements.txt         # Python dependencies
└── README.md
```

---

## Prerequisites

- Python 3.11+
- Docker running on your machine
- Virtual environment activated
- Dependencies installed:

```bash
pip install -r requirements.txt
```

---

## Docker Run: Step-by-Step by Terminal

Use exactly two terminals.

### Terminal 1: Start infrastructure (Redis)

1. Start Redis:

```bash
docker run -d --name redis-inventory \
  -p 6379:6379 \
  redis:7
```

2. Verify the container is up:

```bash
docker ps
```

---

### Terminal 2: Configure app, initialize inventory, then run API

1. Ensure `.env` has these values (already included in the repo):

```env
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

INVENTORY_KEY=inventory:flash_sale
DEFAULT_STOCK=500

APP_HOST=0.0.0.0
APP_PORT=8000
```

2. Start the API server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

3. Initialize inventory (in a separate terminal or new tab):

```bash
python -m scripts.init_inventory
```

This sets the Redis key `inventory:flash_sale` to 500.

You can also pass a custom count:

```bash
python -m scripts.init_inventory --count 1000
```

4. Run the load test (1000 concurrent users competing for 500 items):

```bash
python -m scripts.load_test
```

Custom parameters:

```bash
python -m scripts.load_test --users 2000 --stock 500 --workers 200
```

5. Open Swagger UI:

- http://localhost:8000/docs

---

## API Endpoints

| Method | Endpoint | Purpose | Redis Operation |
|--------|----------|---------|-----------------|
| POST | `/init` | Set inventory to N items | `SET` key |
| GET | `/stock` | Check remaining stock | `GET` key |
| POST | `/buy` | Attempt to purchase one item | `DECR` / `INCR` (rollback) |

---

## Usage Examples (curl)

Initialize inventory:

```bash
curl -X POST "http://localhost:8000/init?count=500"
```

Check stock:

```bash
curl http://localhost:8000/stock
```

Buy one item:

```bash
curl -X POST http://localhost:8000/buy \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_1"}'
```

Buy (when out of stock — returns 409):

```bash
curl -X POST http://localhost:8000/buy \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_late"}'
```

---

## Load Test Expected Results

```
--- Flash Sale Load Test ---
Inventory initialized to 500 items.

Total purchase attempts: 1000
Successful purchases:   500
Out-of-stock responses: 500
Final stock in Redis:   0
Time elapsed:           1.23s
Throughput:             813 req/s

PASS: No overselling detected!
```

What the test verifies:
- Exactly 500 out of 1000 requests succeed
- Exactly 500 requests get "out of stock"
- Final Redis counter is 0 (not negative)
- No duplicate purchases, no overselling

---

## Logging Workflow

You will see log lines such as:

- `Inventory initialized to 500`
- `Purchase OK  | user=user_42 remaining=499`
- `Out of stock | user=user_999`
- `Redis connected`
- `Redis disconnected`

These show exactly which purchase succeeded or failed and the remaining stock at that moment.

---

## Stop and Clean Docker Containers

Stop container:

```bash
docker stop redis-inventory
```

Remove container:

```bash
docker rm redis-inventory
```
