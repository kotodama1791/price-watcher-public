from pathlib import Path

import storage
from watch import log_storage_error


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


def test_postgres_initialization_creates_tables_before_enabling_rls(monkeypatch):
    statements: list[str] = []

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, statement):
            statements.append(" ".join(statement.split()))

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def cursor(self):
            return Cursor()

    backend = storage.PostgresPriceStorage("postgresql://secret-host/database")
    monkeypatch.setattr(backend, "_connect", lambda: Connection())

    backend.initialize()

    create_alert_index = next(i for i, statement in enumerate(statements) if "CREATE TABLE IF NOT EXISTS alert_state" in statement)
    enable_alert_rls_index = statements.index("ALTER TABLE alert_state ENABLE ROW LEVEL SECURITY")
    assert create_alert_index < enable_alert_rls_index


def test_storage_error_exposes_only_safe_diagnostics():
    original = storage.psycopg.errors.UndefinedTable("relation does not exist")

    error = storage.StorageError("initialization", original)

    assert error.operation == "initialization"
    assert error.error_type == "UndefinedTable"
    assert error.sqlstate == "42P01"
    assert error.category == "missing_table"


def test_storage_error_log_does_not_render_connection_text(caplog):
    original = storage.psycopg.OperationalError("postgresql://user:password@private-host/database")
    error = storage.StorageError("initialization", original)

    log_storage_error("データベース初期化失敗", error)

    assert "password" not in caplog.text
    assert "private-host" not in caplog.text
    assert "connection_failed" in caplog.text
