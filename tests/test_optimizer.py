import pytest

from battery.optimizer import Battery, best_schedule

PERFECT = Battery(power_mw=1, capacity_mwh=1, efficiency=1)
LOSSY = Battery(power_mw=1, capacity_mwh=1, efficiency=0.81)

# New York City, 2 November 2026
REAL_DAY = [
    28.80, 27.81, 27.23, 26.47, 27.70, 29.14, 41.28, 46.30, 38.48, 32.82, 33.20, 31.51,
    32.36, 33.79, 35.48, 39.26, 50.95, 62.52, 61.10, 48.41, 39.85, 35.55, 34.42, 29.05,
]


def test_buys_low_and_sells_high():
    result = best_schedule([10, 50], PERFECT)
    assert result.charge_mw == [1, 0]
    assert result.discharge_mw == [0, 1]
    assert result.profit == pytest.approx(40)


def test_losses_reduce_profit():
    # Buy 1 MWh for $10, sell the 0.81 MWh that survives at $50.
    assert best_schedule([10, 50], LOSSY).profit == pytest.approx(0.81 * 50 - 10)


def test_does_nothing_when_the_price_gap_is_too_small():
    assert best_schedule([40, 45], LOSSY).profit == pytest.approx(0, abs=1e-6)


def test_cannot_sell_before_buying():
    assert best_schedule([50, 10], PERFECT).profit == pytest.approx(0, abs=1e-6)


def test_cannot_charge_and_discharge_together_at_negative_prices():
    assert best_schedule([-10], LOSSY).profit == pytest.approx(0, abs=1e-6)


def test_real_day_respects_battery_limits():
    battery = Battery()
    result = best_schedule(REAL_DAY, battery)
    assert result.profit > 0
    assert result.stored_mwh[-1] == 0
    assert max(result.stored_mwh) <= battery.capacity_mwh
    for charge, discharge in zip(result.charge_mw, result.discharge_mw):
        assert charge == 0 or discharge == 0
        assert max(charge, discharge) <= battery.power_mw


@pytest.mark.parametrize("bad", [{"power_mw": 0}, {"capacity_mwh": -1}, {"efficiency": 1.2}])
def test_rejects_impossible_batteries(bad):
    with pytest.raises(ValueError):
        Battery(**bad)
