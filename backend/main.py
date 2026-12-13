from fastapi import FastAPI

app = FastAPI(title="shopping_app backend")


@app.get("/")
def read_root():
    return {"message": "shopping_app backend"}


@app.get("/health")
def health():
    return {"status": "ok"}
