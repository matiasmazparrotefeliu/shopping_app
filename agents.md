# Agents - shopping_app

This project is a shopping application called `shopping_app`, with separate **backend** and **frontend**.

## Backend structure

```
backend/
└── src/
    ├── domain/                  # Pure core (no FastAPI or SQLAlchemy)
    ├── application/             # Use cases (orchestration)
    ├── infrastructure/          # Technical details
    ├── presentation/            # HTTP layer
    └── shared/                  # Pure cross-cutting rules and error taxonomy
```

## Frontend structure

```
frontend/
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

## Rules for agents

- **Zero scope creep:** Create only what is requested, do not touch adjacent code or refactor opportunistically.
- **Minimal viable code:** Write the minimum amount of code needed, without overengineering or new dependencies unless explicitly required.
- **Respect existing style:** Follow the repository's conventions, typing, error handling, and folder structure.
- **Focused tests:** Only to validate new behaviors, no excessive suites or trivial tests.

## Backend (MVP)

- `backend/main.py`: FastAPI entry point with `GET "/"` and `GET "/health"` endpoints.
- `backend/Dockerfile` and `docker-compose.dev.yml`: container and dev compose.
- `backend/src/domain/identity.py`: `DefaultHouseholdProvider` con UUID constante de hogar por defecto (Fase 1).
- `backend/src/infrastructure/db/`: SQLAlchemy base, session, modelos (`shopping_lists`, `shopping_list_items`) y repositorio que inyecta `household_id` desde el proveedor de identidad.
- `backend/alembic/`: configuración y migración inicial (`0001_initial_schema`) que crea ambas tablas con índices y constraints.
- `backend/.env.example`: variables de entorno por entorno (`DATABASE_URL`, `DEFAULT_HOUSEHOLD_ID`, etc.).
- `backend/src/domain/shopping_list.py`: `ShoppingList` con `assert_mutable()`, estados de ciclo de vida (`open`/`completed`/`canceled`) y guard de mutabilidad (SHOP-101).
- `backend/src/application/shopping_list_service.py`: servicio de listas con creación, edición, cancelación, promoción a primaria y lista primaria (SHOP-101).
- `backend/src/presentation/shopping_lists.py`: router de listas con filtro por estado, lista primaria, creación y cancelación (SHOP-101).
- `backend/src/shared/item_rules.py`: reglas puras de normalización de nombre/notas, unidades y cantidades compatibles (SHOP-102).
- `backend/src/shared/text_rules.py`: nombre por defecto con fecha y resolución de `store_type` (SHOP-102).
- `backend/tests/test_shopping_items_api.py` y `test_shopping_lists_api.py`: suites de aceptación de SHOP-101 y SHOP-102.
- `backend/src/domain/shopping_item.py`: métodos `mark_purchased(at)` / `unmark_purchased()` para transición de compra con idempotencia (SHOP-103).
- `backend/src/domain/shopping_mode_rules.py`: reglas puras de agrupamiento por rubro, orden alfabético y contadores de progreso (SHOP-103 / FIX-SHOP-003).
- `backend/src/application/shopping_item_service.py`: `set_item_purchased_state()` y `get_shopping_mode_view()` (SHOP-103).
- `backend/src/presentation/shopping_item_schemas.py`: `SetPurchasedRequest`, `ShoppingModeGroupResponse`, `ShoppingModeResponse` (SHOP-103).
- `backend/src/presentation/shopping_list_items.py`: endpoints `PATCH .../purchased` y `GET .../shopping-mode` (SHOP-103).
- `backend/tests/test_shopping_mode_api.py`: tests de aceptación CA-01 a CA-08 + 422 (SHOP-103).
- `backend/src/domain/shopping_list.py`: `EmptyCompletedListError` para el cierre sin ítems comprados (SHOP-104).
- `backend/src/application/shopping_list_lifecycle_service.py`: `ShoppingListLifecycleService` con `complete_list()`, `get_history()` y `duplicate_list()` (SHOP-104).
- `backend/src/presentation/shopping_lists.py`: endpoints `POST .../complete`, `GET /history` y `POST .../duplicate` (SHOP-104).
- `backend/tests/test_shopping_list_completion_api.py`: tests de aceptación CA-01 a CA-09 del cierre, traslado, historial y duplicación (SHOP-104).
- FIX-SHOP-001: `ShoppingListLifecycleService.get_history()` devuelve el resumen de progreso (`total_items`, `purchased_items`) para `/history`; `backend/src/presentation/shopping_lists.py` ya no importa `ShoppingItemService` ni `shopping_mode_rules.py`.
- FIX-SHOP-002: `backend/src/presentation/exception_handlers.py` centraliza la traducción de excepciones a HTTP (404/409/422), registrado en `backend/main.py`; `backend/src/shared/errors.py` concentra la taxonomía (`AppError` base + `ListNotOpenError`, `EmptyCompletedListError`, `ItemNotFoundError`, `ShoppingListNotFoundError`, `ShoppingListItemNotFoundError`); `shopping_lists.py` y `shopping_list_items.py` ya no traducen excepciones con `try/except`.
- FIX-SHOP-003: `backend/src/shared/shopping_mode_rules.py` se movió a `backend/src/domain/shopping_mode_rules.py`; `backend/src/shared/` ya no importa módulos de `backend/src/domain/` y la lógica de agrupamiento, orden y contadores se mantiene sin cambios.
- FIX-SHOP-004: la decisión de consolidación y el uso de `item_rules.py` se concentran en `ShoppingItemService.add_or_consolidate_item()`; `backend/src/infrastructure/db/item_repositories.py` ya no importa `item_rules` y queda limitado a buscar/insertar/actualizar (`find_pending_item`, `create_item`, `update_item`), sin cambios en la matriz de consolidación ni en los códigos 201/200.

## Out of scope

No extra configuration, additional documentation, or auxiliary scripts not requested.
