# Mingos Microservices (MSAMingos)

A decomposed microservices architecture for the Mingos restaurant management system, split into 6 focused services communicating via REST APIs.

## Architecture

| Service | Port | Database | Responsibilities |
| :--- | :--- | :--- | :--- |
| **`menu-service`** | `8010` | `mingos_menu` | Manages `MenuCategory` and `MenuItem` catalog and availability. |
| **`inventory-service`** | `8011` | `mingos_inventory` | Manages `Ingredient`, `Supplier`, `PurchaseOrder`, stock levels, and atomic stock consumption (`/api/ingredients/consume/`). |
| **`recipe-service`** | `8012` | `mingos_recipe` | Links menu items to ingredient requirements. |
| **`order-service`** | `8013` | `mingos_orders` | Handles `CustomerOrder` and `OrderItem` lifecycle; enriches items via menu-service and orchestrates inventory consumption via recipe-service. |
| **`analytics-service`** | `8014` | *No DB* | Aggregator service querying orders, menu, and inventory for dashboard KPIs and reporting. |
| **`frontend-gateway`** | `8000` | *No DB* | Django web application rendering the complete user interface, proxying actions to microservices via REST. |

## Quick Start (Local)

### Prerequisites
- Python 3.11+
- MySQL 8.0 running on `127.0.0.1:3306` with credentials `root` / `VAri@1234`
- Required Python packages: `Django>=5.0`, `djangorestframework`, `mysqlclient`, `requests`

### Run All Services
```bash
cd MSAMingos
./run_all.sh
```
This script will:
1. Verify MySQL connection.
2. Create the 4 databases (`mingos_menu`, `mingos_inventory`, `mingos_recipe`, `mingos_orders`) if they do not exist.
3. Run Django migrations across all 4 database-backed services.
4. Seed service databases from the monolith database (if present).
5. Start all 6 services concurrently on their respective ports.

Access the application in your browser at:
**http://127.0.0.1:8000**

Logs for each service are stored in `MSAMingos/.logs/`.

---

## Running with Docker Compose

Alternatively, start MySQL and all services in containers:
```bash
cd MSAMingos
docker compose up --build
```

---

## API Endpoints Reference

### Menu Service (`:8010`)
- `GET /api/categories/` — List menu categories
- `GET /api/menu-items/` — List menu items (optional `?category=<id>`)
- `GET, PATCH /api/menu-items/<id>/` — Menu item details & availability update

### Inventory Service (`:8011`)
- `GET /api/ingredients/` — List ingredients with current stock
- `GET /api/ingredients/low-stock/` — List ingredients below safety threshold
- `POST /api/ingredients/consume/` — Atomically deduct ingredient stock
- `GET /api/suppliers/` — List suppliers
- `GET, POST /api/purchase-orders/` — List and create purchase orders

### Recipe Service (`:8012`)
- `GET, POST /api/recipes/` — List/create recipe ingredient linkages (filter `?menu_item_id=<id>`)
- `POST /api/recipes/clear/` — Clear recipe lines for a menu item

### Order Service (`:8013`)
- `GET, POST /api/orders/` — List recent orders / create new order (triggers recipe check & inventory deduction)
- `GET /api/orders/<id>/` — Order detail
- `PATCH /api/orders/<id>/status/` — Update order status
- `GET /api/orders/stats/` — Total order count and revenue
- `GET /api/orders/daily-sales/` — 7-day daily sales history
- `GET /api/orders/top-items/` — Top selling items
- `GET /api/orders/category-revenue/` — Revenue breakdown by category

### Analytics Service (`:8014`)
- `GET /api/analytics/dashboard/` — Aggregated KPIs across all services
- `GET /api/analytics/sales/` — Aggregated sales trends
- `GET /api/analytics/inventory/` — Aggregated low-stock alerts & recent POs
