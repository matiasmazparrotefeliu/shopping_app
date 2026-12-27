from fastapi import FastAPI

from src.presentation.exception_handlers import register_domain_error_handlers
from src.presentation.shopping_lists import router as shopping_lists_router
from src.presentation.shopping_list_items import router as shopping_list_items_router

app = FastAPI(title="shopping_app backend")
register_domain_error_handlers(app)

app.include_router(shopping_lists_router)
app.include_router(shopping_list_items_router)


@app.get("/")
def read_root():
    return {"message": "shopping_app backend"}


@app.get("/health")
def health():
    return {"status": "ok"}
