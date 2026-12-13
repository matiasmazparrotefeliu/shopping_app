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

## Notes

- The listed folders are the main ones, without files beyond the structure requested.
- Backend: layers `domain`, `application`, `infrastructure`, and `presentation` under `backend/src`.
- Frontend: App Router under `app/`, Phase 1 shopping module under `features/shopping/`, and shared pieces under `shared/`.
