"""
tests/test_simulation.py — Unit tests for simulate.py

Tests the calculations, determinism, reproducibility, safety guard (dry run vs
live opt-in), and Flagsmith SDK event interactions using mocks so NO events are
dispatched to live Flagsmith.
"""

from unittest.mock import MagicMock, patch
import pytest

from simulate import (
    DEFAULT_GHOST_RATE,
    DEFAULT_SEED,
    DEFAULT_SLASH_RATE,
    FLAG_NAME,
    PRIMARY_EVENT,
    SYNTHETIC_PREFIX,
    generate_synthetic_identity,
    get_flagsmith_client,
    resolve_variant_from_flag,
    run_simulation,
    should_convert,
)


def create_mock_flag(variant_value: str):
    """Create a mock Flagsmith Flag object."""
    flag = MagicMock()
    flag.value = variant_value
    flag.variant = variant_value
    return flag


def test_synthetic_identity_format_and_uniqueness():
    """Verify synthetic identity format is deterministic, unique, and starts with synthetic prefix."""
    id1 = generate_synthetic_identity(1, seed=42)
    id2 = generate_synthetic_identity(2, seed=42)
    id1_again = generate_synthetic_identity(1, seed=42)

    assert id1.startswith(SYNTHETIC_PREFIX)
    assert id2.startswith(SYNTHETIC_PREFIX)
    assert id1 != id2
    assert id1 == id1_again


def test_resolve_variant_from_flag():
    """Verify flag value extraction for allowed variants and rejection of invalid ones."""
    assert resolve_variant_from_flag(create_mock_flag("ghost_text")) == "ghost_text"
    assert resolve_variant_from_flag(create_mock_flag("slash_menu")) == "slash_menu"

    with pytest.raises(ValueError, match="Invalid flag variant"):
        resolve_variant_from_flag(create_mock_flag("invalid_variant"))


def test_simulation_reproducibility_with_fixed_seed():
    """Verify simulation is 100% reproducible given the same seed and assignments."""
    def mock_get_experiment_flag(feature_name, identifier):
        assert feature_name == FLAG_NAME
        user_num = int(identifier.split("-")[2])
        variant = "ghost_text" if user_num % 2 == 1 else "slash_menu"
        return create_mock_flag(variant)

    client1 = MagicMock()
    client1.get_experiment_flag.side_effect = mock_get_experiment_flag

    client2 = MagicMock()
    client2.get_experiment_flag.side_effect = mock_get_experiment_flag

    res1 = run_simulation(client=client1, user_count=100, seed=DEFAULT_SEED, progress_interval=0)
    res2 = run_simulation(client=client2, user_count=100, seed=DEFAULT_SEED, progress_interval=0)

    assert res1["assigned_counts"] == res2["assigned_counts"]
    assert res1["conversion_counts"] == res2["conversion_counts"]
    assert res1["conversion_rates"] == res2["conversion_rates"]
    assert res1["absolute_difference_pp"] == res2["absolute_difference_pp"]


def test_simulation_calculations_and_metrics():
    """Verify conversion rate formulas and absolute percentage point difference."""
    client = MagicMock()
    client.get_experiment_flag.side_effect = lambda feature_name, identifier: (
        create_mock_flag("ghost_text")
        if int(identifier.split("-")[2]) <= 60
        else create_mock_flag("slash_menu")
    )

    results = run_simulation(
        client=client,
        user_count=100,
        seed=123,
        rates={"ghost_text": 0.50, "slash_menu": 0.25},
        progress_interval=0,
    )

    assigned = results["assigned_counts"]
    converted = results["conversion_counts"]
    rates = results["conversion_rates"]

    assert assigned["ghost_text"] == 60
    assert assigned["slash_menu"] == 40
    assert assigned["ghost_text"] + assigned["slash_menu"] == 100

    assert rates["ghost_text"] == pytest.approx(converted["ghost_text"] / 60)
    assert rates["slash_menu"] == pytest.approx(converted["slash_menu"] / 40)

    expected_diff = (rates["ghost_text"] - rates["slash_menu"]) * 100.0
    assert results["absolute_difference_pp"] == pytest.approx(expected_diff)


def test_simulation_default_dry_run_does_not_send_events():
    """Verify default execution (send_to_flagsmith=False) performs dry run and sends NO events."""
    client = MagicMock()
    client.get_experiment_flag.return_value = create_mock_flag("ghost_text")

    # Run with default arguments (send_to_flagsmith defaults to False)
    results = run_simulation(
        client=client,
        user_count=20,
        seed=42,
        rates={"ghost_text": 1.0, "slash_menu": 0.0},
        progress_interval=0,
    )

    assert results["send_to_flagsmith"] is False
    # No conversion events dispatched
    client.track_event.assert_not_called()
    # No flush dispatched
    client.flush_events.assert_not_called()


def test_simulation_live_mode_sends_events_only_when_opted_in():
    """Verify live event delivery occurs when send_to_flagsmith=True is explicitly enabled."""
    client = MagicMock()
    client.get_experiment_flag.return_value = create_mock_flag("ghost_text")

    results = run_simulation(
        client=client,
        user_count=20,
        seed=42,
        rates={"ghost_text": 1.0, "slash_menu": 0.0},
        progress_interval=0,
        send_to_flagsmith=True,
    )

    assert results["send_to_flagsmith"] is True
    # 20 exposure checks via get_experiment_flag
    assert client.get_experiment_flag.call_count == 20
    # 20 conversions tracked with PRIMARY_EVENT
    assert client.track_event.call_count == 20
    for call in client.track_event.call_args_list:
        assert call.kwargs["event"] == PRIMARY_EVENT
        assert call.kwargs["identifier"].startswith(SYNTHETIC_PREFIX)

    # Flush called
    client.flush_events.assert_called_once()


def test_get_flagsmith_client_respects_enable_events_flag():
    """Verify get_flagsmith_client initializes Flagsmith with enable_events matched to mode."""
    with patch("simulate.Flagsmith") as mock_fs_class:
        with patch.dict("os.environ", {"FLAGSMITH_SERVER_KEY": "ser.test_key"}):
            get_flagsmith_client(enable_events=False)
            mock_fs_class.assert_called_with(environment_key="ser.test_key", enable_events=False)

            get_flagsmith_client(enable_events=True)
            mock_fs_class.assert_called_with(environment_key="ser.test_key", enable_events=True)
