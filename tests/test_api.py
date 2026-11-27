import pytest
from unittest.mock import MagicMock
from app import create_app, converted_uids

VALID_UID = "12345678-1234-5678-1234-567812345678"
INVALID_UID = "invalid-uid-not-uuid"


@pytest.fixture(autouse=True)
def clear_converted_uids():
    converted_uids.clear()
    yield
    converted_uids.clear()


@pytest.fixture
def mock_flagsmith():
    mock_client = MagicMock()
    # Mock get_experiment_flag to return a flag object with variant 'ghost_text'
    mock_flag = MagicMock()
    mock_flag.variant = "ghost_text"
    mock_flag.value = "ghost_text"
    mock_client.get_experiment_flag.return_value = mock_flag
    return mock_client


@pytest.fixture
def client(mock_flagsmith):
    app = create_app(client=mock_flagsmith)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_valid_uid_returns_allowed_variant(client, mock_flagsmith):
    response = client.get(f"/api/variant?uid={VALID_UID}")
    assert response.status_code == 200
    data = response.get_json()
    assert data["variant"] in ["ghost_text", "slash_menu"]
    mock_flagsmith.get_experiment_flag.assert_called_once_with(
        feature_name="ai_ui_variant",
        identifier=VALID_UID,
    )


def test_invalid_uid_returns_400(client):
    response = client.get(f"/api/variant?uid={INVALID_UID}")
    assert response.status_code == 400
    assert response.get_json() == {"error": "invalid_uid"}

    response_missing = client.get("/api/variant")
    assert response_missing.status_code == 400
    assert response_missing.get_json() == {"error": "missing_uid"}


def test_unknown_event_returns_400(client):
    response = client.post("/api/event", json={"uid": VALID_UID, "event": "unknown_random_event"})
    assert response.status_code == 400
    assert response.get_json() == {"error": "unknown_event"}


def test_valid_event_forwarded_and_deduped(client, mock_flagsmith):
    # First acceptance call forwards to Flagsmith SDK
    response = client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
    assert response.status_code == 204
    mock_flagsmith.track_event.assert_called_once_with(
        event="ai_suggestion_accepted",
        identifier=VALID_UID,
    )

    # Second acceptance call with the same UID is deduplicated (not forwarded again)
    mock_flagsmith.track_event.reset_mock()
    response_dup = client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
    assert response_dup.status_code == 204
    mock_flagsmith.track_event.assert_not_called()


def test_first_ai_used_event_supported(client, mock_flagsmith):
    response = client.post("/api/event", json={"uid": VALID_UID, "event": "first_ai_used"})
    assert response.status_code == 204
    mock_flagsmith.track_event.assert_called_once_with(
        event="first_ai_used",
        identifier=VALID_UID,
    )


def test_flagsmith_unavailable_returns_502():
    app = create_app(client=None)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res_variant = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res_variant.status_code == 502
        assert res_variant.get_json() == {"error": "flagsmith_unavailable"}

        res_event = test_client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
        assert res_event.status_code == 502
        assert res_event.get_json() == {"error": "flagsmith_unavailable"}
