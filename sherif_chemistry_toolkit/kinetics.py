from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, log
from statistics import mean
from typing import Iterable


class KineticsInputError(ValueError):
    """Raised when the kinetics module receives invalid academic input."""


MAX_SIMULATION_POINTS = 10_000


def _require_finite(label: str, *values: float) -> None:
    if not all(isfinite(value) for value in values):
        raise KineticsInputError(f"{label} must contain only finite numbers.")


def _require_finite_result(label: str, *values: float) -> None:
    if not all(isfinite(value) for value in values):
        raise KineticsInputError(f"{label} is outside the supported numeric range.")


@dataclass
class RegressionResult:
    slope: float
    intercept: float
    r_squared: float
    predicted: list[float]


@dataclass
class RateLawKnownResult:
    expression: str
    substituted_expression: str
    rate_value: float
    overall_order: float
    active_reactants: list[str]


@dataclass
class RateLawExperimentalResult:
    reactants: list[str]
    raw_orders: dict[str, float]
    display_orders: dict[str, float]
    overall_order: float
    rate_constant: float
    expression: str
    log_r_squared: float
    predicted_rates: list[float]


@dataclass
class OrderFit:
    order: int
    name: str
    transform_label: str
    formula: str
    transformed_y: list[float]
    regression: RegressionResult
    inferred_k: float
    intercept_meaning: str
    inferred_initial_value: float
    physically_reasonable: bool


@dataclass
class OrderDetectionResult:
    best_fit: OrderFit
    fits: dict[int, OrderFit]


@dataclass
class HalfLifeResult:
    order: int
    formula: str
    substitution: str
    value: float
    dependency_note: str


@dataclass
class SimulationPoint:
    time: float
    concentration: float
    transformed_value: float | None


KINETICS_EXAMPLES = {
    "first_order": {
        "title": "First-order concentration-time example",
        "order": 1,
        "k": 0.0200,
        "initial_concentration": 0.800,
        "time_end": 60.0,
        "time_data": [
            (0.0, 0.8000),
            (10.0, 0.6549),
            (20.0, 0.5363),
            (30.0, 0.4390),
            (40.0, 0.3595),
            (50.0, 0.2943),
            (60.0, 0.2410),
        ],
    },
    "second_order": {
        "title": "Second-order concentration-time example",
        "order": 2,
        "k": 0.4000,
        "initial_concentration": 0.500,
        "time_end": 8.0,
        "time_data": [
            (0.0, 0.5000),
            (1.0, 0.4167),
            (2.0, 0.3571),
            (3.0, 0.3125),
            (4.0, 0.2778),
            (6.0, 0.2273),
            (8.0, 0.1923),
        ],
    },
    "rate_law": {
        "title": "Rate law from trial data",
        "known_mode": {
            "k": 0.5000,
            "A": 0.2000,
            "B": 0.1000,
            "order_A": 2.0,
            "order_B": 1.0,
        },
        "trials": [
            {"A": 0.10, "B": 0.10, "rate": 0.00050},
            {"A": 0.20, "B": 0.10, "rate": 0.00200},
            {"A": 0.10, "B": 0.20, "rate": 0.00100},
            {"A": 0.20, "B": 0.20, "rate": 0.00400},
        ],
    },
}


def format_number(value: float, digits: int = 4) -> str:
    if abs(value) >= 1_000 or (0 < abs(value) < 0.001):
        return f"{value:.{digits}e}"
    return f"{value:.{digits}f}"


def format_order(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.3f}".rstrip("0").rstrip(".")


def build_rate_expression(orders: dict[str, float]) -> str:
    terms: list[str] = []
    for reactant, order in orders.items():
        if abs(order) < 1e-12:
            continue
        if abs(order - 1.0) < 1e-12:
            terms.append(f"[{reactant}]")
        else:
            terms.append(f"[{reactant}]^{format_order(order)}")
    if not terms:
        return "rate = k"
    return "rate = k " + " ".join(terms)


def _snap_order(value: float) -> float:
    for candidate in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        if abs(value - candidate) <= 0.08:
            return candidate
    return round(value, 3)


def _gaussian_elimination(matrix: list[list[float]], vector: list[float]) -> list[float]:
    size = len(vector)
    augmented = [row[:] + [vector[index]] for index, row in enumerate(matrix)]
    for pivot_column in range(size):
        pivot_row = max(range(pivot_column, size), key=lambda row: abs(augmented[row][pivot_column]))
        pivot_value = augmented[pivot_row][pivot_column]
        if abs(pivot_value) < 1e-12:
            raise KineticsInputError("The experimental data are not independent enough to solve the rate law.")
        augmented[pivot_column], augmented[pivot_row] = augmented[pivot_row], augmented[pivot_column]
        scale = augmented[pivot_column][pivot_column]
        for column in range(pivot_column, size + 1):
            augmented[pivot_column][column] /= scale
        for row in range(size):
            if row == pivot_column:
                continue
            factor = augmented[row][pivot_column]
            if abs(factor) < 1e-12:
                continue
            for column in range(pivot_column, size + 1):
                augmented[row][column] -= factor * augmented[pivot_column][column]
    return [augmented[row][size] for row in range(size)]


def linear_regression(xs: list[float], ys: list[float]) -> RegressionResult:
    if len(xs) != len(ys):
        raise KineticsInputError("The x-data and y-data must contain the same number of entries.")
    if len(xs) < 2:
        raise KineticsInputError("At least two data points are required for regression.")
    _require_finite("Regression input", *xs, *ys)
    mean_x = mean(xs)
    mean_y = mean(ys)
    ss_xx = sum((x_value - mean_x) ** 2 for x_value in xs)
    if abs(ss_xx) < 1e-12:
        raise KineticsInputError("The time values must not all be identical.")
    ss_xy = sum((x_value - mean_x) * (y_value - mean_y) for x_value, y_value in zip(xs, ys))
    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    predicted = [slope * x_value + intercept for x_value in xs]
    ss_tot = sum((y_value - mean_y) ** 2 for y_value in ys)
    ss_res = sum((y_value - estimate) ** 2 for y_value, estimate in zip(ys, predicted))
    if abs(ss_tot) < 1e-12:
        r_squared = 1.0 if abs(ss_res) < 1e-12 else 0.0
    else:
        r_squared = 1.0 - (ss_res / ss_tot)
    _require_finite_result("Regression result", slope, intercept, r_squared, *predicted)
    return RegressionResult(slope=slope, intercept=intercept, r_squared=r_squared, predicted=predicted)


def evaluate_rate_law(k_value: float, concentrations: dict[str, float], orders: dict[str, float]) -> RateLawKnownResult:
    _require_finite("Rate-law inputs", k_value, *concentrations.values(), *orders.values())
    if k_value <= 0:
        raise KineticsInputError("The rate constant k must be positive.")
    active_reactants = [reactant for reactant, order in orders.items() if abs(order) > 1e-12]
    if not active_reactants:
        raise KineticsInputError("Provide at least one non-zero reaction order.")
    rate_value = k_value
    substituted_terms = [format_number(k_value)]
    for reactant in active_reactants:
        concentration = concentrations[reactant]
        order = orders[reactant]
        if concentration <= 0:
            raise KineticsInputError(f"The concentration for reactant {reactant} must be positive.")
        try:
            rate_value *= concentration ** order
        except OverflowError as error:
            raise KineticsInputError("The calculated rate is outside the supported numeric range.") from error
        substituted_terms.append(f"({format_number(concentration)})^{format_order(order)}")
    expression = build_rate_expression({reactant: orders[reactant] for reactant in active_reactants})
    substituted_expression = " x ".join(substituted_terms)
    overall_order = sum(orders[reactant] for reactant in active_reactants)
    _require_finite_result("Rate-law result", rate_value, overall_order)
    return RateLawKnownResult(
        expression=expression,
        substituted_expression=substituted_expression,
        rate_value=rate_value,
        overall_order=overall_order,
        active_reactants=active_reactants,
    )


def infer_rate_law_from_trials(trials: list[dict[str, float]], reactants: list[str] | None = None) -> RateLawExperimentalResult:
    if len(trials) < 3:
        raise KineticsInputError("Enter at least three trials to infer a rate law from data.")
    if reactants is None:
        reactants = [key for key in trials[0] if key != "rate"]
    active_reactants: list[str] = []
    for reactant in reactants:
        if any(reactant in trial for trial in trials):
            active_reactants.append(reactant)
    if not active_reactants:
        raise KineticsInputError("No reactant concentration columns were detected.")
    parameter_count = len(active_reactants) + 1
    if len(trials) < parameter_count:
        raise KineticsInputError("More independent trials are required to determine the reaction orders.")

    design_matrix: list[list[float]] = []
    log_rates: list[float] = []
    for index, trial in enumerate(trials, start=1):
        if "rate" not in trial:
            raise KineticsInputError(f"Trial {index} is missing an observed rate.")
        _require_finite(f"Trial {index}", *trial.values())
        if trial["rate"] <= 0:
            raise KineticsInputError(f"Trial {index} must have a positive observed rate.")
        row = [1.0]
        for reactant in active_reactants:
            concentration = trial.get(reactant)
            if concentration is None or concentration <= 0:
                raise KineticsInputError(
                    f"Trial {index} must have a positive concentration for reactant {reactant}."
                )
            row.append(log(concentration))
        design_matrix.append(row)
        log_rates.append(log(trial["rate"]))

    normal_matrix: list[list[float]] = []
    rhs_vector: list[float] = []
    for row_index in range(parameter_count):
        normal_matrix.append(
            [
                sum(design_matrix[item_index][row_index] * design_matrix[item_index][column_index] for item_index in range(len(trials)))
                for column_index in range(parameter_count)
            ]
        )
        rhs_vector.append(sum(design_matrix[item_index][row_index] * log_rates[item_index] for item_index in range(len(trials))))

    coefficients = _gaussian_elimination(normal_matrix, rhs_vector)
    _require_finite_result("Fitted rate-law coefficients", *coefficients)
    regression_predictions = [
        sum(coefficients[column_index] * row[column_index] for column_index in range(parameter_count))
        for row in design_matrix
    ]
    log_mean = mean(log_rates)
    ss_tot = sum((value - log_mean) ** 2 for value in log_rates)
    ss_res = sum((value - estimate) ** 2 for value, estimate in zip(log_rates, regression_predictions))
    log_r_squared = 1.0 if abs(ss_tot) < 1e-12 else 1.0 - (ss_res / ss_tot)

    raw_orders = {reactant: coefficients[index + 1] for index, reactant in enumerate(active_reactants)}
    display_orders = {reactant: _snap_order(order_value) for reactant, order_value in raw_orders.items()}
    rate_constants: list[float] = []
    for trial in trials:
        denominator = 1.0
        for reactant in active_reactants:
            denominator *= trial[reactant] ** display_orders[reactant]
        trial_k = trial["rate"] / denominator
        rate_constants.append(trial_k)
    fitted_k = mean(rate_constants)
    predicted_rates: list[float] = []
    for trial in trials:
        denominator = 1.0
        for reactant in active_reactants:
            denominator *= trial[reactant] ** display_orders[reactant]
        predicted_rates.append(fitted_k * denominator)
    overall_order = sum(display_orders.values())
    _require_finite_result(
        "Fitted rate-law result",
        fitted_k,
        log_r_squared,
        overall_order,
        *predicted_rates,
    )
    expression = build_rate_expression(display_orders)
    return RateLawExperimentalResult(
        reactants=active_reactants,
        raw_orders=raw_orders,
        display_orders=display_orders,
        overall_order=overall_order,
        rate_constant=fitted_k,
        expression=expression,
        log_r_squared=log_r_squared,
        predicted_rates=predicted_rates,
    )


def detect_reaction_order(time_data: list[tuple[float, float]]) -> OrderDetectionResult:
    if len(time_data) < 3:
        raise KineticsInputError("At least three concentration-time points are required to determine reaction order.")
    times = [point[0] for point in time_data]
    concentrations = [point[1] for point in time_data]
    _require_finite("Concentration-time data", *times, *concentrations)
    if any(concentration < 0 for concentration in concentrations):
        raise KineticsInputError("Concentration values cannot be negative.")

    fits: dict[int, OrderFit] = {}
    zero_regression = linear_regression(times, concentrations)
    zero_k = -zero_regression.slope
    fits[0] = OrderFit(
        order=0,
        name="Zero order",
        transform_label="[A] vs t",
        formula="[A]t = [A]0 - kt",
        transformed_y=concentrations,
        regression=zero_regression,
        inferred_k=zero_k,
        intercept_meaning="[A]0",
        inferred_initial_value=zero_regression.intercept,
        physically_reasonable=zero_k > 0,
    )

    positive_concentrations = all(concentration > 0 for concentration in concentrations)
    if positive_concentrations:
        first_values = [log(concentration) for concentration in concentrations]
        first_regression = linear_regression(times, first_values)
        first_k = -first_regression.slope
        fits[1] = OrderFit(
            order=1,
            name="First order",
            transform_label="ln[A] vs t",
            formula="ln[A]t = ln[A]0 - kt",
            transformed_y=first_values,
            regression=first_regression,
            inferred_k=first_k,
            intercept_meaning="ln[A]0",
            inferred_initial_value=exp(first_regression.intercept),
            physically_reasonable=first_k > 0,
        )
        second_values = [1.0 / concentration for concentration in concentrations]
        second_regression = linear_regression(times, second_values)
        second_k = second_regression.slope
        fits[2] = OrderFit(
            order=2,
            name="Second order",
            transform_label="1/[A] vs t",
            formula="1/[A]t = 1/[A]0 + kt",
            transformed_y=second_values,
            regression=second_regression,
            inferred_k=second_k,
            intercept_meaning="1/[A]0",
            inferred_initial_value=(1.0 / second_regression.intercept) if abs(second_regression.intercept) > 1e-12 else float("inf"),
            physically_reasonable=second_k > 0,
        )
    best_fit = max(fits.values(), key=lambda fit: fit.regression.r_squared)
    return OrderDetectionResult(best_fit=best_fit, fits=fits)


def calculate_half_life(order: int, k_value: float, initial_concentration: float | None = None) -> HalfLifeResult:
    _require_finite("Half-life inputs", k_value, *(() if initial_concentration is None else (initial_concentration,)))
    if k_value <= 0:
        raise KineticsInputError("The rate constant k must be positive.")
    if order == 0:
        if initial_concentration is None or initial_concentration <= 0:
            raise KineticsInputError("Zero-order half-life requires a positive initial concentration [A]0.")
        value = initial_concentration / (2.0 * k_value)
        _require_finite_result("Half-life result", value)
        return HalfLifeResult(
            order=0,
            formula="t1/2 = [A]0 / (2k)",
            substitution=f"t1/2 = {format_number(initial_concentration)} / (2 x {format_number(k_value)})",
            value=value,
            dependency_note="For zero-order kinetics, the half-life depends directly on the initial concentration.",
        )
    if order == 1:
        value = log(2.0) / k_value
        _require_finite_result("Half-life result", value)
        return HalfLifeResult(
            order=1,
            formula="t1/2 = ln(2) / k",
            substitution=f"t1/2 = 0.6931 / {format_number(k_value)}",
            value=value,
            dependency_note="For first-order kinetics, the half-life is constant and does not depend on [A]0.",
        )
    if order == 2:
        if initial_concentration is None or initial_concentration <= 0:
            raise KineticsInputError("Second-order half-life requires a positive initial concentration [A]0.")
        value = 1.0 / (k_value * initial_concentration)
        _require_finite_result("Half-life result", value)
        return HalfLifeResult(
            order=2,
            formula="t1/2 = 1 / (k[A]0)",
            substitution=f"t1/2 = 1 / ({format_number(k_value)} x {format_number(initial_concentration)})",
            value=value,
            dependency_note="For second-order kinetics, the half-life becomes shorter as [A]0 increases.",
        )
    raise KineticsInputError("Only zero-, first-, and second-order half-life calculations are supported.")


def concentration_at_time(order: int, initial_concentration: float, k_value: float, time_value: float) -> float:
    _require_finite("Concentration simulation inputs", initial_concentration, k_value, time_value)
    if initial_concentration <= 0:
        raise KineticsInputError("The initial concentration [A]0 must be positive.")
    if k_value <= 0:
        raise KineticsInputError("The rate constant k must be positive.")
    if time_value < 0:
        raise KineticsInputError("Time cannot be negative.")
    try:
        if order == 0:
            result = max(initial_concentration - k_value * time_value, 0.0)
        elif order == 1:
            result = initial_concentration * exp(-k_value * time_value)
        elif order == 2:
            result = 1.0 / ((1.0 / initial_concentration) + (k_value * time_value))
        else:
            raise KineticsInputError("Only zero-, first-, and second-order simulations are supported.")
    except OverflowError as error:
        raise KineticsInputError("The simulated concentration is outside the supported numeric range.") from error
    _require_finite_result("Simulated concentration", result)
    return result


def transformed_concentration(order: int, concentration: float) -> float | None:
    _require_finite("Concentration", concentration)
    if order == 0:
        return concentration
    if concentration <= 0:
        return None
    if order == 1:
        return log(concentration)
    if order == 2:
        return 1.0 / concentration
    raise KineticsInputError("Only zero-, first-, and second-order transforms are supported.")


def simulate_concentration(
    order: int,
    initial_concentration: float,
    k_value: float,
    time_end: float,
    points: int = 25,
) -> list[SimulationPoint]:
    _require_finite("Simulation time range", time_end)
    if time_end <= 0:
        raise KineticsInputError("The time range must be positive.")
    if not isinstance(points, int) or points < 2 or points > MAX_SIMULATION_POINTS:
        raise KineticsInputError(f"Use an integer number of simulation points from 2 through {MAX_SIMULATION_POINTS:,}.")
    time_step = time_end / float(points - 1)
    simulation: list[SimulationPoint] = []
    for index in range(points):
        time_value = time_step * index
        concentration = concentration_at_time(order, initial_concentration, k_value, time_value)
        simulation.append(
            SimulationPoint(
                time=time_value,
                concentration=concentration,
                transformed_value=transformed_concentration(order, concentration),
            )
        )
    return simulation


def instantaneous_rate(order: int, k_value: float, initial_concentration: float, time_value: float) -> tuple[float, float]:
    concentration = concentration_at_time(order, initial_concentration, k_value, time_value)
    if order == 0:
        disappearance_rate = k_value if concentration > 0 else 0.0
    elif order == 1:
        disappearance_rate = k_value * concentration
    elif order == 2:
        disappearance_rate = k_value * (concentration ** 2)
    else:
        raise KineticsInputError("Only zero-, first-, and second-order instantaneous rates are supported.")
    tangent_slope = -disappearance_rate
    _require_finite_result("Instantaneous rate", disappearance_rate, tangent_slope)
    return disappearance_rate, tangent_slope


def guide_text() -> str:
    return "\n".join(
        [
            "Kinetics Guide",
            "",
            "1. Reaction rate",
            "Rate measures how quickly concentrations change with time. For a reactant, -d[A]/dt is used so the rate stays positive.",
            "",
            "2. Order definitions",
            "Zero order: rate = k",
            "First order: rate = k[A]",
            "Second order: rate = k[A]^2",
            "",
            "3. Integrated rate laws",
            "Zero order: [A]t = [A]0 - kt",
            "First order: ln[A]t = ln[A]0 - kt",
            "Second order: 1/[A]t = 1/[A]0 + kt",
            "",
            "4. Half-life rules",
            "Zero order: t1/2 = [A]0 / (2k)",
            "First order: t1/2 = 0.693 / k",
            "Second order: t1/2 = 1 / (k[A]0)",
            "",
            "5. Graph interpretation tips",
            "A straight [A] vs t plot suggests zero order.",
            "A straight ln[A] vs t plot suggests first order.",
            "A straight 1/[A] vs t plot suggests second order.",
            "The slope gives k after the correct sign convention is applied.",
        ]
    )


def study_explanation_text() -> str:
    return "\n".join(
        [
            "Why the reaction slows down over time",
            "",
            "As reactant molecules are consumed, fewer effective collisions occur each second. That lowers the observed rate unless the mechanism is zero order over the studied range.",
            "",
            "Why different plots are used",
            "",
            "Each integrated rate law becomes linear in a different transformed variable. Linear plots are convenient because the slope and intercept reveal k and the initial concentration behavior directly.",
            "",
            "Why first-order half-life is constant",
            "",
            "For first-order decay, a fixed fraction of the reactant disappears in each equal time interval. Because the same fraction is lost every time, the half-life stays constant no matter what [A]0 was.",
            "",
            "Why rate law order is not always the same as stoichiometry",
            "",
            "Stoichiometric coefficients describe the overall balanced equation. Reaction order comes from the mechanism and must be measured experimentally. Multi-step mechanisms often produce orders that do not match the overall coefficients.",
        ]
    )


def model_to_rows(points: Iterable[SimulationPoint]) -> list[list[str]]:
    rows: list[list[str]] = []
    for point in points:
        transformed = "" if point.transformed_value is None else format_number(point.transformed_value, digits=5)
        rows.append(
            [
                format_number(point.time, digits=3),
                format_number(point.concentration, digits=5),
                transformed,
            ]
        )
    return rows
