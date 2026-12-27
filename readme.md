# shopping_app

Shopping application with separate **backend** and **frontend**.

## Structure

```
shopping_app/
├── agents.md          # Instructions for agents
├── readme.md          # This file
├── backend/
│   └── src/
│       ├── domain/                  # Pure core (no FastAPI or SQLAlchemy)
│       ├── application/             # Use cases (orchestration)
│       ├── infrastructure/          # Technical details
│       ├── presentation/            # HTTP layer
│       └── shared/                  # Pure cross-cutting rules and error taxonomy
└── frontend/
    └── src/
        ├── app/
        │   ├── (main)/
        │   │   ├── lists/
        │   │   │   └── [listId]/
        │   │   ├── inventory/        # Reserved Phase 2
        │   │   └── menus/            # Reserved Phase 3
        │   └── layout.tsx
        │   └── manifest.ts
        │
        ├── features/
        │   └── shopping/             # Phase 1: Shopping List module
        │       ├── api/
        │       ├── components/
        │       └── model/
        │       └── index.ts
        │
        └── shared/
            ├── api/
            ├── ui/
            └── lib/
```

## Backend

- `backend/main.py`: FastAPI app with `GET "/"` and `GET "/health"` endpoints.
- `backend/requirements.txt`: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `pytest` and `httpx`.
- `backend/Dockerfile`: `python:3.11-slim` image, exposes port `8000`.
- `docker-compose.dev.yml`: `backend` service at repo root, ports `8000:8000`, dev volume for hot-reload.
- `backend/.env.example`: environment variables example (`DATABASE_URL`, `DEFAULT_HOUSEHOLD_ID`, etc.).
- `backend/src/domain/identity.py`: `DefaultHouseholdProvider` with constant household UUID for Phase 1.
- `backend/src/infrastructure/db/`: SQLAlchemy base, session, models (`shopping_lists`, `shopping_list_items`) and repository injecting `household_id`.
- `backend/alembic/`: Alembic configuration and initial migration (`0001_initial_schema`).
- `backend/src/domain/shopping_list.py`: `ShoppingList` with `assert_mutable()` guard for mutable lists (SHOP-101).
- `backend/src/application/shopping_list_service.py`: shopping list service with create, edit, cancel and primary list logic (SHOP-101).
- `backend/src/presentation/shopping_lists.py`: router of shopping lists with status filter, primary list and cancellation endpoints (SHOP-101).
- `backend/src/shared/item_rules.py`: pure rules for item name/notes normalization and quantity/unit conversion (SHOP-102).
- `backend/src/shared/text_rules.py`: pure rules for default names and store type resolution (SHOP-102).
- `backend/tests/test_shopping_items_api.py` and `test_shopping_lists_api.py`: acceptance test suites for SHOP-101 and SHOP-102.
- `backend/src/domain/shopping_item.py` and `backend/src/domain/shopping_mode_rules.py`: SHOP-103 purchase transition with idempotency (`mark_purchased` / `unmark_purchased`) and pure rules for the Shopping Mode view (FIX-SHOP-003).
- SHOP-103 endpoints on the items router: `PATCH /api/v1/shopping-lists/{list_id}/items/{item_id}/purchased` and `GET /api/v1/shopping-lists/{list_id}/shopping-mode`.
- FIX-SHOP-001: `GET /api/v1/shopping-lists/history` progress summary (`total_items` / `purchased_items`) is computed in `backend/src/application/shopping_list_lifecycle_service.py`; `backend/src/presentation/shopping_lists.py` no longer imports `ShoppingItemService` or `shopping_mode_rules.py`.
- FIX-SHOP-002: central exception-to-HTTP mapping in `backend/src/presentation/exception_handlers.py` registered in `backend/main.py` (404/409/422), plus central error taxonomy in `backend/src/shared/errors.py` (`AppError` base class with `ListNotOpenError`, `EmptyCompletedListError`, `ItemNotFoundError`, `ShoppingListNotFoundError` and `ShoppingListItemNotFoundError`); list and item routers no longer contain `try/except` translation blocks.
- FIX-SHOP-003: `shopping_mode_rules.py` moved from `backend/src/shared/` to `backend/src/domain/`; no file under `backend/src/shared/` imports `backend/src/domain/`, and grouping, sorting and progress-counter logic remains unchanged.
- FIX-SHOP-004: consolidation decisions and `item_rules.py` usage are concentrated in `ShoppingItemService.add_or_consolidate_item()`; `backend/src/infrastructure/db/item_repositories.py` no longer imports `item_rules` and is limited to find/insert/update operations (`find_pending_item`, `create_item`, `update_item`), with the consolidation matrix and 201/200 status codes unchanged.

## Notes

- The listed folders are the main ones, without files beyond the structure requested.
- Backend: `main.py` at `backend/` root with `/` and `/health` endpoints; Dockerized via `backend/Dockerfile` and `docker-compose.dev.yml`. Layers `domain`, `infrastructure`, `application` and `presentation` are implemented in Phase 1 (SHOP-100 to SHOP-103).
- Frontend: App Router under `app/`, Phase 1 shopping module under `features/shopping/`, and shared pieces under `shared/`.
