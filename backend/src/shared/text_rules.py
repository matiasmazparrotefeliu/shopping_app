from datetime import date


def generate_default_name(today: date) -> str:
    return f"Compra {today.day:02d}/{today.month:02d}"


def resolve_new_list_name(name: str | None, today: date) -> str:
    if name is None or not name.strip():
        return generate_default_name(today)
    return name.strip()


def resolve_store_type(store_type: str | None) -> str | None:
    return store_type.strip() if store_type and store_type.strip() else None
