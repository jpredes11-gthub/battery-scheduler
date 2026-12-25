"""Find the most profitable charging schedule for a battery, given known prices."""

from dataclasses import dataclass
from math import sqrt

import cvxpy as cp


@dataclass(frozen=True)
class Battery:
    power_mw: float = 1.0        # fastest it can charge or discharge
    capacity_mwh: float = 4.0    # most energy it can hold
    efficiency: float = 0.85     # share of the energy bought that can be sold again

    def __post_init__(self):
        if self.power_mw <= 0 or self.capacity_mwh <= 0:
            raise ValueError("power and capacity must be above 0")
        if not 0 < self.efficiency <= 1:
            raise ValueError("efficiency must be above 0 and at most 1")


@dataclass(frozen=True)
class Schedule:
    charge_mw: list[float]     # bought from the grid each hour
    discharge_mw: list[float]  # sold to the grid each hour
    stored_mwh: list[float]    # energy in the battery at the end of each hour
    profit: float              # dollars


def best_schedule(prices: list[float], battery: Battery) -> Schedule:
    """Maximise profit over the given hours. The battery starts and ends empty."""
    if not prices:
        raise ValueError("no prices given")
    hours = len(prices)

    # The decisions the solver makes.
    charge = cp.Variable(hours, nonneg=True)
    discharge = cp.Variable(hours, nonneg=True)
    stored = cp.Variable(hours + 1, nonneg=True)
    is_charging = cp.Variable(hours, boolean=True)

    # Energy is lost both ways, so split the round-trip loss evenly.
    one_way = sqrt(battery.efficiency)

    rules = [
        stored[0] == 0,
        stored[hours] == 0,
        stored <= battery.capacity_mwh,
        stored[1:] == stored[:-1] + one_way * charge - discharge / one_way,
        # Never charge and discharge in the same hour. Without this, negative
        # prices would let the solver "earn" money by wasting energy.
        charge <= battery.power_mw * is_charging,
        discharge <= battery.power_mw * (1 - is_charging),
    ]

    # Each step is one hour, so MW and MWh are the same number here.
    profit = cp.sum(cp.multiply(prices, discharge - charge))
    problem = cp.Problem(cp.Maximize(profit), rules)
    problem.solve(solver=cp.HIGHS)
    if problem.status != cp.OPTIMAL:
        raise RuntimeError(f"No schedule found: {problem.status}")

    def clean(values):
        return [round(float(v), 4) + 0.0 for v in values]

    return Schedule(
        charge_mw=clean(charge.value),
        discharge_mw=clean(discharge.value),
        stored_mwh=clean(stored.value[1:]),
        profit=float(problem.value),
    )
