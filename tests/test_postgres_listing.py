from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.adapters.http.main import get_audit_service, list_events
from src.adapters.postgres_store import PostgresAuditStore
from src.domain.errors import AuditReadUnavailable


@pytest.fixture
def store():
    instance = object.__new__(PostgresAuditStore)
    with patch.object(instance, "_get_cursor") as connection:
        yield instance, connection.return_value.__enter__.return_value


@pytest.mark.parametrize("total", [0, 49, 50, 51, 100])
def test_page_boundaries(store, total):
    reader, cursor = store
    remaining = [SimpleNamespace(cursor=f"{i:03}") for i in reversed(range(total))]
    before = None
    seen = []
    with patch.object(reader, "_map_row", side_effect=lambda row: row):
        while True:
            cursor.fetchall.return_value = remaining[:51]
            page = reader.list(before=before, limit=50)
            params = cursor.execute.call_args.args[1]
            assert params == ([before, 51] if before else [51])
            assert page.events == list(reversed(remaining[:50]))
            seen.extend(reversed(page.events))
            remaining = remaining[50:]
            assert page.has_more is bool(remaining)
            assert page.next_cursor == (page.events[0].cursor if page.events else None)
            if not remaining:
                break
            before = page.next_cursor
    assert [row.cursor for row in seen] == [f"{i:03}" for i in reversed(range(total))]


def test_failed_page_is_retryable(store):
    reader, cursor = store
    cursor.execute.side_effect = [RuntimeError("internal detail"), None]
    cursor.fetchall.return_value = []
    with pytest.raises(AuditReadUnavailable) as failure:
        reader.list(before="050")
    assert isinstance(failure.value.__cause__, RuntimeError)
    assert reader.list(before="050").events == []
    assert cursor.execute.call_args_list[0] == cursor.execute.call_args_list[1]


def test_http_failure_is_distinct_from_empty_history():
    service = MagicMock()
    service.list_events.side_effect = [
        AuditReadUnavailable("private error detail"),
        SimpleNamespace(events=[], next_cursor=None, has_more=False),
    ]
    app = FastAPI()
    app.get("/api/events")(list_events)
    app.dependency_overrides[get_audit_service] = lambda: service
    client = TestClient(app)
    response = client.get("/api/events?before=050")
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "TALOS_AUDIT_UNAVAILABLE"}}
    retry = client.get("/api/events?before=050")
    assert retry.status_code == 200
    assert retry.json() == {"items": [], "next_cursor": None, "has_more": False}
