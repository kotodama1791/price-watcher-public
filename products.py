"""Validation and safe updates for the existing products.json catalog."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path


class ProductCatalogError(ValueError):
    """A safe error while reading or writing the local product catalog."""


class ProductAlreadyRegisteredError(ProductCatalogError):
    """A matching source and item code already exists in the product catalog."""


def load_products(path: Path) -> list[dict]:
    config = _read_catalog(path)
    products = config.get("products", [])
    if not isinstance(products, list):
        raise ProductCatalogError("products must be a list")
    default_threshold = config.get("default_drop_percent", 30)
    for product in products:
        if not isinstance(product, dict):
            raise ProductCatalogError("each product must be an object")
        for key in ("id", "name", "url"):
            if not product.get(key):
                raise ProductCatalogError(f"product is missing required field: {key}")
        product.setdefault("threshold_percent", default_threshold)
        product.setdefault("enabled", True)
        if not isinstance(product["enabled"], bool):
            raise ProductCatalogError("product enabled must be true or false")
    return products


def preview_yahoo_product(path: Path, *, item_code: str, name: str, url: str, price_yen: int) -> dict:
    """Validate a proposed disabled Yahoo product without writing the catalog."""
    products = load_products(path)
    if any(product.get("source", "dummy") == "yahoo" and product.get("item_code") == item_code for product in products):
        raise ProductAlreadyRegisteredError("Yahoo product is already registered")
    config = _read_catalog(path)
    return {
        "id": _yahoo_product_id(item_code),
        "name": name,
        "url": url,
        "source": "yahoo",
        "item_code": item_code,
        "threshold_percent": config.get("default_drop_percent", 30),
        "enabled": False,
        # Validation metadata only; never persisted as a price-history observation.
        "validated_price_yen": price_yen,
    }


def register_yahoo_product(path: Path, product_preview: dict) -> dict:
    """Atomically append a verified, disabled Yahoo product to products.json."""
    product = {key: value for key, value in product_preview.items() if key != "validated_price_yen"}
    products = load_products(path)
    if any(
        existing.get("source", "dummy") == "yahoo" and existing.get("item_code") == product["item_code"]
        for existing in products
    ):
        raise ProductAlreadyRegisteredError("Yahoo product is already registered")
    config = _read_catalog(path)
    existing_ids = {existing["id"] for existing in products}
    if product["id"] in existing_ids:
        raise ProductCatalogError("generated product id already exists")
    config["products"] = products + [product]
    _write_catalog_atomically(path, config)
    return product


def _read_catalog(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ProductCatalogError("could not read products catalog") from exc
    if not isinstance(config, dict):
        raise ProductCatalogError("products catalog must be an object")
    return config


def _write_catalog_atomically(path: Path, config: dict) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(config, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, path)
    except OSError as exc:
        raise ProductCatalogError("could not write products catalog") from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


def _yahoo_product_id(item_code: str) -> str:
    readable = re.sub(r"[^a-z0-9]+", "-", item_code.lower()).strip("-")[:32] or "item"
    digest = hashlib.sha256(item_code.encode("utf-8")).hexdigest()[:10]
    return f"yahoo-{readable}-{digest}"
