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
│       └── presentation/            # HTTP layer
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
- `backend/requirements.txt`: `fastapi`, `uvicorn[standard]`, `sqlalchemy` and `alembic`.
- `backend/Dockerfile`: `python:3.11-slim` image, exposes port `8000`.
- `docker-compose.dev.yml`: `backend` service at repo root, ports `8000:8000`, dev volume for hot-reload.
- `backend/.env.example`: environment variables example (`DATABASE_URL`, `DEFAULT_HOUSEHOLD_ID`, etc.).
- `backend/src/domain/identity.py`: `DefaultHouseholdProvider` with constant household UUID for Phase 1.
- `backend/src/infrastructure/db/`: SQLAlchemy base, session, models (`shopping_lists`, `shopping_list_items`) and repository injecting `household_id`.
- `backend/alembic/`: Alembic configuration and initial migration (`0001_initial_schema`).

## Notes

- The listed folders are the main ones, without files beyond the structure requested.
- Backend: `main.py` at `backend/` root with `/` and `/health` endpoints; Dockerized via `backend/Dockerfile` and `docker-compose.dev.yml`. Layers `domain` and `infrastructure` are created in Phase 1 (SHOP-100); `application` and `presentation` remain reserved for later phases.
- Frontend: App Router under `app/`, Phase 1 shopping module under `features/shopping/`, and shared pieces under `shared/`.
