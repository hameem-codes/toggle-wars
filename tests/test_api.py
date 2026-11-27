import pytest
from unittest.mock import MagicMock
from app import create_app, converted_uids, converted_lock

VALID_UID = "12345678-1234-5678-1234-567812345678"
INVALID_UID = "invalid-uid-not-uuid"


@pytest.fixture(autouse=True)
def clear_converted_uids():
    with converted_lock:
        converted_uids.clear()
    yield
    with converted_lock:
        converted_uids.clear()


@pytest.fixture
def mock_flagsmith():
    mock_client = MagicMock()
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


def test_index_serves_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Toggle Wars" in response.data
    assert b"example.py" in response.data
    assert b"ai_suggestion_accepted" in response.data
    assert b"btnNewUser" in response.data
    assert b"interactionSlot" in response.data


def test_consistent_variant_assignment_across_repeated_requests(client, mock_flagsmith):
    """Verify that the same UUID consistently receives the assigned variant across repeated calls."""
    res1 = client.get(f"/api/variant?uid={VALID_UID}")
    assert res1.status_code == 200
    assert res1.get_json() == {"variant": "ghost_text"}

    res2 = client.get(f"/api/variant?uid={VALID_UID}")
    assert res2.status_code == 200
    assert res2.get_json() == {"variant": "ghost_text"}

    assert mock_flagsmith.get_experiment_flag.call_count == 2
    for call in mock_flagsmith.get_experiment_flag.call_args_list:
        assert call.kwargs["identifier"] == VALID_UID
        assert call.kwargs["feature_name"] == "ai_ui_variant"


def test_slash_menu_variant_assignment(mock_flagsmith):
    """Verify that when slash_menu is returned by Flagsmith, the API outputs slash_menu."""
    mock_flag = MagicMock()
    mock_flag.variant = "slash_menu"
    mock_flag.value = "slash_menu"
    mock_flagsmith.get_experiment_flag.return_value = mock_flag

    app = create_app(client=mock_flagsmith)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res.status_code == 200
        assert res.get_json() == {"variant": "slash_menu"}


def test_variant_prefers_value_when_variant_is_control(mock_flagsmith):
    """Regression test: when flag.variant is 'control' and flag.value is 'ghost_text', return 'ghost_text'."""
    mock_flag = MagicMock()
    mock_flag.variant = "control"
    mock_flag.value = "ghost_text"
    mock_flagsmith.get_experiment_flag.return_value = mock_flag

    app = create_app(client=mock_flagsmith)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res.status_code == 200
        assert res.get_json() == {"variant": "ghost_text"}


def test_variant_prefers_value_when_variant_is_treatment(mock_flagsmith):
    """Regression test: when flag.variant is 'treatment' and flag.value is 'slash_menu', return 'slash_menu'."""
    mock_flag = MagicMock()
    mock_flag.variant = "treatment"
    mock_flag.value = "slash_menu"
    mock_flagsmith.get_experiment_flag.return_value = mock_flag

    app = create_app(client=mock_flagsmith)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res.status_code == 200
        assert res.get_json() == {"variant": "slash_menu"}


def test_invalid_flag_config_returns_500(mock_flagsmith):
    """Verify that when neither flag.value nor flag.variant matches allowed variants, 500 is returned."""
    mock_flag = MagicMock()
    mock_flag.variant = "unrecognized_variant"
    mock_flag.value = "unrecognized_value"
    mock_flagsmith.get_experiment_flag.return_value = mock_flag

    app = create_app(client=mock_flagsmith)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res.status_code == 500
        assert res.get_json() == {"error": "invalid_flag_config"}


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


def test_primary_acceptance_event_forwarded_only_once_per_uuid(client, mock_flagsmith):
    """Verify primary acceptance event is forwarded to Flagsmith exactly once per UUID."""
    # First acceptance forwards event
    res1 = client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
    assert res1.status_code == 204
    mock_flagsmith.track_event.assert_called_once_with(
        event="ai_suggestion_accepted",
        identifier=VALID_UID,
    )

    # Subsequent acceptances for the same UUID are deduplicated and not forwarded again
    mock_flagsmith.track_event.reset_mock()
    res2 = client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
    assert res2.status_code == 204
    mock_flagsmith.track_event.assert_not_called()


def test_legacy_or_unknown_event_cannot_block_primary_metric(client, mock_flagsmith):
    """Verify that a legacy event (first_ai_used) or unknown event does not suppress subsequent primary conversion."""
    # Legacy event is rejected and NOT added to converted registry
    res_legacy = client.post("/api/event", json={"uid": VALID_UID, "event": "first_ai_used"})
    assert res_legacy.status_code == 400
    assert res_legacy.get_json() == {"error": "unknown_event"}
    mock_flagsmith.track_event.assert_not_called()

    # Subsequent primary metric event succeeds and is forwarded
    res_primary = client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
    assert res_primary.status_code == 204
    mock_flagsmith.track_event.assert_called_once_with(
        event="ai_suggestion_accepted",
        identifier=VALID_UID,
    )


def test_flagsmith_unavailable_is_deterministic_without_env_key(monkeypatch):
    """Verify 502 responses are deterministic when Flagsmith is unavailable, regardless of local .env."""
    monkeypatch.delenv("FLAGSMITH_SERVER_KEY", raising=False)
    monkeypatch.delenv("FLAGSMITH_ENVIRONMENT_KEY", raising=False)

    # Passing client=None explicitly creates app with no Flagsmith client
    app = create_app(client=None)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        res_variant = test_client.get(f"/api/variant?uid={VALID_UID}")
        assert res_variant.status_code == 502
        assert res_variant.get_json() == {"error": "flagsmith_unavailable"}

        res_event = test_client.post("/api/event", json={"uid": VALID_UID, "event": "ai_suggestion_accepted"})
        assert res_event.status_code == 502
        assert res_event.get_json() == {"error": "flagsmith_unavailable"}
