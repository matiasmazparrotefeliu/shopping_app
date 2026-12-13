# Agents - shopping_app

This project is a shopping application called `shopping_app`, with separate **backend** and **frontend**.

## Backend structure

```
backend/
└── src/
    ├── domain/                  # Pure core (no FastAPI or SQLAlchemy)
    ├── application/             # Use cases (orchestration)
    ├── infrastructure/          # Technical details
    └── presentation/            # HTTP layer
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
- Layers `domain`, `application`, `infrastructure`, `presentation` under `backend/src/` are reserved for later phases; not created in the MVP to avoid overengineering.

## Out of scope

No extra configuration, additional documentation, or auxiliary scripts not requested.
