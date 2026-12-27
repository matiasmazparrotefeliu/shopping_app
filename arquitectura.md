# Arquitectura de `shopping_app` (backend Fase 1)

Diagramas basados exclusivamente en componentes existentes en el código
(SHOP-101 a SHOP-104, FIX-SHOP-001). No se representan abstracciones ni migraciones futuras.

## 1. Capas y dependencias

```mermaid
flowchart TB
    subgraph P["presentation · HTTP (FastAPI)"]
        main["main.py"]
        rlists["shopping_lists.py<br/>/api/v1/shopping-lists"]
        ritems["shopping_list_items.py<br/>/items · /purchased · /shopping-mode"]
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
    end

    subgraph S["shared · reglas puras"]
        irl["item_rules.py"]
        trl["text_rules.py"]
        smr["shopping_mode_rules.py"]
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

    rlists --> slsvc
    rlists --> lcsvc
    ritems --> itsvc

    slsvc --> lr
    slsvc --> dlist
    slsvc --> trl
    itsvc --> lr
    itsvc --> ir
    itsvc --> irl
    itsvc --> smr
    itsvc --> ditem
    lcsvc --> lr
    lcsvc --> ir
    lcsvc --> itsvc
    lcsvc --> smr
    lcsvc --> trl

    lr --> dlist
    lr --> dident
    lr --> trl
    lr --> mdl
    ir --> ditem
    ir --> irl
    ir --> mdl
    smr --> ditem

    mdl --> ses
    alm -. migra .-> db
    ses --> db
```

Notas de lectura:

- `application` importa repositorios concretos de `infrastructure` (no hay
  interfaces de repositorio, composition root ni `Depends`).
- `presentation` también importa `domain` (excepciones `ListNotOpenError`,
  `EmptyCompletedListError`).
- El resumen de progreso de `/history` (`total_items` / `purchased_items`) se
  calcula en `ShoppingListLifecycleService.get_history()` usando
  `shared/shopping_mode_rules.py` (FIX-SHOP-001).
- `shared/shopping_mode_rules.py` depende de `domain/shopping_item.py`.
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
    S->>RP: add_or_consolidate(...)
    RP->>RU: sum_quantities · units_compatible · resolve_category_on_merge
    RP->>DB: buscar existente / insertar / actualizar + commit
    RP-->>S: (ShoppingItem, created)
    S-->>R: ShoppingItem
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
| Schemas Pydantic | `backend/src/presentation/shopping_list_schemas.py`, `shopping_item_schemas.py` |
| Servicios de listas / ítems / ciclo de vida | `backend/src/application/shopping_list_service.py`, `shopping_item_service.py`, `shopping_list_lifecycle_service.py` |
| Entidades y reglas de dominio | `backend/src/domain/shopping_list.py`, `shopping_item.py`, `identity.py` |
| Reglas puras | `backend/src/shared/item_rules.py`, `text_rules.py`, `shopping_mode_rules.py` |
| Repositorios | `backend/src/infrastructure/db/repositories.py`, `item_repositories.py` |
| Modelos / sesión / base | `backend/src/infrastructure/db/models.py`, `session.py`, `base.py` |
| Migraciones | `backend/alembic/versions/0001_*.py`, `0002_*.py`, `0003_*.py` |
