# Arquitectura de `shopping_app` (backend Fase 1)

Diagramas basados exclusivamente en componentes existentes en el código
(SHOP-101 a SHOP-104, FIX-SHOP-001, FIX-SHOP-002, FIX-SHOP-003, FIX-SHOP-004). No se representan abstracciones ni migraciones futuras.

## 1. Capas y dependencias

```mermaid
flowchart TB
    subgraph P["presentation · HTTP (FastAPI)"]
        main["main.py"]
        rlists["shopping_lists.py<br/>/api/v1/shopping-lists"]
        ritems["shopping_list_items.py<br/>/items · /purchased · /shopping-mode"]
        exh["exception_handlers.py<br/>excepciones → 404/409/422"]
        slsch["shopping_list_schemas.py"]
        itemsch["shopping_item_schemas.py"]
    end

    subgraph A["application · casos de uso"]
        slsvc["ShoppingListService<br/>shopping_list_service.py"]
        itsvc["ShoppingItemService<br/>shopping_item_service.py"]
        lcsvc["ShoppingListLifecycleService<br/>shopping_list_lifecycle_service.py"]
    end

    subgraph D["domain · puro (sin FastAPI ni SQLAlchemy)"]
        dlist["ShoppingList + assert_mutable()<br/>shopping_list.py"]
        ditem["ShoppingItem + mark_purchased()<br/>shopping_item.py"]
        dident["DefaultHouseholdProvider<br/>identity.py"]
        smr["shopping_mode_rules.py"]
    end

    subgraph S["shared · reglas puras + taxonomía de errores (hoja)"]
        irl["item_rules.py"]
        trl["text_rules.py"]
        err["errors.py<br/>AppError + errores"]
    end

    subgraph I["infrastructure · SQLAlchemy + Alembic"]
        lr["ShoppingListRepository<br/>repositories.py"]
        ir["ShoppingListItemRepository<br/>item_repositories.py"]
        mdl["models.py"]
        ses["session.py · base.py"]
        alm["alembic (0001 → 0003)"]
    end

    db[("SQLite<br/>shopping_app.db")]

    main --> rlists
    main --> ritems
    main --> exh
    exh --> err

    rlists --> slsvc
    rlists --> lcsvc
    ritems --> itsvc

    slsvc --> lr
    slsvc --> dlist
    slsvc --> err
    slsvc --> trl
    itsvc --> lr
    itsvc --> ir
    itsvc --> irl
    itsvc --> smr
    itsvc --> ditem
    itsvc --> err
    lcsvc --> lr
    lcsvc --> ir
    lcsvc --> itsvc
    lcsvc --> smr
    lcsvc --> err
    lcsvc --> trl

    lr --> dlist
    lr --> dident
    lr --> trl
    lr --> mdl
    ir --> ditem
    ir --> mdl
    smr --> ditem
    dlist --> err

    mdl --> ses
    alm -. migra .-> db
    ses --> db
```

Notas de lectura:

- `application` importa repositorios concretos de `infrastructure` (no hay
  interfaces de repositorio, composition root ni `Depends`).
- `presentation/exception_handlers.py` es el único lugar que traduce excepciones
  de dominio (`ListNotOpenError`, `EmptyCompletedListError`) y de aplicación
  (`ShoppingListNotFoundError`, `ShoppingListItemNotFoundError`) a HTTP
  404/409/422 (FIX-SHOP-002).
- `shared/errors.py` es la taxonomía central de errores (`AppError` como base
  de `ListNotOpenError`, `EmptyCompletedListError`, `ItemNotFoundError`,
  `ShoppingListNotFoundError` y `ShoppingListItemNotFoundError`); es un módulo
  hoja sin imports de `src/`, consumido por `domain`, `application` y
  `presentation/exception_handlers.py` (FIX-SHOP-002).
- El resumen de progreso de `/history` (`total_items` / `purchased_items`) se
  calcula en `ShoppingListLifecycleService.get_history()` usando
  `domain/shopping_mode_rules.py` (FIX-SHOP-001 / FIX-SHOP-003).
- `shared/` no importa módulos de `domain/`; `domain/shopping_mode_rules.py`
  depende de `domain/shopping_item.py` (FIX-SHOP-003).
- La decisión de consolidación y el uso de `shared/item_rules.py` se concentran
  en `ShoppingItemService.add_or_consolidate_item()` (FIX-SHOP-004);
  `ShoppingListItemRepository` solo busca, inserta y actualiza registros
  (`find_pending_item`, `create_item`, `update_item`) y no importa `item_rules`.
- Cada operación de repositorio abre su propio `SessionLocal`.

## 2. Flujo representativo: alta/consolidación de ítem

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant R as shopping_list_items.py
    participant S as ShoppingItemService
    participant RU as item_rules.py
    participant RP as ShoppingListItemRepository
    participant DB as SQLite (SessionLocal)

    C->>R: POST /api/v1/shopping-lists/{list_id}/items
    R->>S: add_or_consolidate_item(...)
    S->>S: _ensure_list_open() → 404/409
    S->>RU: normalize_item_name · normalize_notes · resolve_quantity_unit
    S->>RP: find_pending_item(list_id, normalized_name, notes)
    RP->>DB: SELECT ítem pendiente equivalente
    RP-->>S: ShoppingItem | None
    S->>RU: units_compatible · sum_quantities · resolve_category_on_merge
    alt sin existente o unidades incompatibles
        S->>RP: create_item(...)
        RP->>DB: INSERT + commit
        RP-->>S: ShoppingItem (created=True)
    else ambos sin cantidad
        Note over S: devuelve el existente sin persistir (created=False)
    else consolidación con cantidades compatibles
        S->>RP: update_item(list_id, item_id, quantity, unit, category)
        RP->>DB: UPDATE + commit
        RP-->>S: ShoppingItem (created=False)
    end
    S-->>R: (ShoppingItem, created)
    R-->>C: 201 creado · 200 consolidado · 404/409 errores de dominio
```

## 3. Runtime y despliegue

```mermaid
flowchart LR
    compose["docker-compose.dev.yml"] --> cont["Contenedor backend<br/>uvicorn main:app · :8000<br/>HEALTHCHECK + hot reload"]
    cont --> db[("SQLite shopping_app.db<br/>(gitignored)")]
    fe["frontend/ — solo esqueleto de directorios<br/>(Fase 2/3)"] -. reservado .-> cont
    ci[".github/workflows<br/>solo guard de rama master←develop"] -. no ejecuta tests .-> compose
```

## 4. Mapa archivo → componente

| Componente | Archivo |
|---|---|
| App FastAPI (`/`, `/health`) | `backend/main.py` |
| Routers de listas | `backend/src/presentation/shopping_lists.py` |
| Routers de ítems | `backend/src/presentation/shopping_list_items.py` |
| Mapeo central de excepciones → HTTP | `backend/src/presentation/exception_handlers.py` |
| Schemas Pydantic | `backend/src/presentation/shopping_list_schemas.py`, `shopping_item_schemas.py` |
| Servicios de listas / ítems / ciclo de vida | `backend/src/application/shopping_list_service.py`, `shopping_item_service.py`, `shopping_list_lifecycle_service.py` |
| Entidades y reglas de dominio | `backend/src/domain/shopping_list.py`, `shopping_item.py`, `identity.py`, `shopping_mode_rules.py` |
| Reglas puras | `backend/src/shared/item_rules.py`, `text_rules.py` |
| Taxonomía de errores (`AppError` + clases) | `backend/src/shared/errors.py` |
| Repositorios | `backend/src/infrastructure/db/repositories.py`, `item_repositories.py` |
| Modelos / sesión / base | `backend/src/infrastructure/db/models.py`, `session.py`, `base.py` |
| Migraciones | `backend/alembic/versions/0001_*.py`, `0002_*.py`, `0003_*.py` |
