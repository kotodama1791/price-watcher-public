from pathlib import Path

import storage


def test_create_storage_uses_sqlite_when_database_url_is_unset(tmp_path):
    backend = storage.create_storage(None, tmp_path / "history.sqlite3")

    assert isinstance(backend, storage.PriceStorage)


def test_create_storage_uses_postgres_when_database_url_is_set(monkeypatch):
    created_with: list[str] = []

    class FakePostgresStorage:
        def __init__(self, database_url: str):
            created_with.append(database_url)

    monkeypatch.setattr(storage, "PostgresPriceStorage", FakePostgresStorage)

    backend = storage.create_storage("postgresql://secret-host/database", Path("unused.sqlite3"))

    assert isinstance(backend, FakePostgresStorage)
    assert created_with == ["postgresql://secret-host/database"]


def test_postgres_backend_requires_ssl_and_disables_prepared_statements(monkeypatch):
    calls: list[tuple[tuple, dict]] = []

    def fake_connect(*args, **kwargs):
        calls.append((args, kwargs))
        return object()

    monkeypatch.setattr(storage.psycopg, "connect", fake_connect)

    backend = storage.PostgresPriceStorage("postgresql://secret-host/database")
    backend._connect()

    assert calls == [
        (("postgresql://secret-host/database",), {"sslmode": "require", "prepare_threshold": None})
    ]
